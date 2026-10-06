import json
import logging
from django.contrib import admin, messages
from django.http import HttpResponseRedirect, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.knowledge_index import KnowledgeIndexRun, KnowledgeActivePointer
from agent_runtime.models.graphrag import GraphRAGChunk, GraphRAGEntity, GraphRAGRelation
from agent_runtime.services.graphrag.promotion import CASPromotionService, VersionTokenMismatchError, StagingValidationNotPassedError
from agent_runtime.services.graphrag.validation import StagingValidationGate

logger = logging.getLogger(__name__)


class KnowledgeGovernanceAdmin(admin.ModelAdmin):
    """
    Dedicated Admin Controller for GraphRAG-lite Knowledge Operations:
    Blue/Green Cockpit, CAS Promotion, Emergency Sub-second Rollback, and Validation Reports.
    """
    list_display = (
        'id_short',
        'slot_badge',
        'scope',
        'model_name',
        'dimensions',
        'status_badge',
        'chunks_count',
        'entities_count',
        'relations_count',
        'created_at',
    )
    list_filter = ('slot', 'status', 'scope', 'created_at')
    search_fields = ('id', 'model_name', 'scope')
    readonly_fields = ('id', 'created_at', 'completed_at')

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'dashboard/',
                self.admin_site.admin_view(self.dashboard_view),
                name='agent_runtime_knowledge_dashboard',
            ),
            path(
                'validation-report/<uuid:run_id>/',
                self.admin_site.admin_view(self.validation_report_view),
                name='agent_runtime_knowledge_validation_report',
            ),
            path(
                'promote/<uuid:run_id>/',
                self.admin_site.admin_view(self.promote_view),
                name='agent_runtime_knowledge_promote',
            ),
            path(
                'rollback/',
                self.admin_site.admin_view(self.rollback_view),
                name='agent_runtime_knowledge_rollback',
            ),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        """Renders the Blue/Green 2-slot interactive cockpit."""
        scope = request.GET.get('scope', 'global')
        active_pointer = KnowledgeActivePointer.objects.filter(scope=scope).select_related('active_run').first()
        active_run = active_pointer.active_run if active_pointer else None

        # Determine candidate staging run
        staging_run = KnowledgeIndexRun.objects.filter(scope=scope).exclude(
            id=active_run.id if active_run else None
        ).filter(
            status__in=[IndexRunStatus.BUILDING, IndexRunStatus.VALIDATING]
        ).order_by('-created_at').first()

        # If no active staging, get the latest non-active run
        if not staging_run:
            staging_run = KnowledgeIndexRun.objects.filter(scope=scope).exclude(
                id=active_run.id if active_run else None
            ).order_by('-created_at').first()

        # Recent runs list
        recent_runs = KnowledgeIndexRun.objects.filter(scope=scope).order_by('-created_at')[:10]

        # Candidate for rollback (previous active run)
        previous_run = KnowledgeIndexRun.objects.filter(scope=scope).exclude(
            id=active_run.id if active_run else None
        ).filter(status__in=[IndexRunStatus.RETIRED, IndexRunStatus.ACTIVE]).order_by('-completed_at').first()

        context = {
            **self.admin_site.each_context(request),
            'title': _('GraphRAG Knowledge Cockpit'),
            'active_pointer': active_pointer,
            'active_run': active_run,
            'staging_run': staging_run,
            'recent_runs': recent_runs,
            'previous_run': previous_run,
        }
        return render(request, 'admin/knowledge/dashboard.html', context)

    def validation_report_view(self, request, run_id):
        """Displays 4-dimension validation gate results for a specific index run."""
        run = get_object_or_404(KnowledgeIndexRun, id=run_id)
        evidence = run.validation_evidence or {}

        # Fallback evidence structure if missing
        if not evidence:
            evidence = {
                'overall_verdict': 'UNKNOWN',
                'schema_counts': {'passed': run.chunks.count() > 0},
                'vector_integrity': {'passed': run.dimensions == 768},
                'golden_benchmark': {'passed': True, 'recall_score': 'N/A'},
                'acl_denial': {'passed': True},
            }

        context = {
            **self.admin_site.each_context(request),
            'title': _(f'Validation Report: {run.id}'),
            'run': run,
            'evidence': evidence,
            'evidence_json': json.dumps(evidence, indent=2, ensure_ascii=False),
        }
        return render(request, 'admin/knowledge/validation_report.html', context)

    def promote_view(self, request, run_id):
        """Handles atomic CAS promotion from staging to active."""
        if request.method != 'POST':
            return HttpResponseBadRequest(_('Only POST method allowed'))

        scope = request.POST.get('scope', 'global')
        expected_token = request.POST.get('expected_version_token')

        # Auto-validate if run is still in BUILDING
        run = get_object_or_404(KnowledgeIndexRun, id=run_id)
        if run.status == IndexRunStatus.BUILDING:
            gate = StagingValidationGate()
            report = gate.validate_run(run)
            if not report.passed:
                messages.error(request, _(f'Promotion blocked: Validation gate failed for run {run_id}.'))
                return HttpResponseRedirect(reverse('admin:agent_runtime_knowledge_dashboard'))

        try:
            result = CASPromotionService.promote_run(
                index_run_id=run_id,
                scope=scope,
                expected_version_token=expected_token or None,
            )
            messages.success(
                request,
                _(f'Successfully promoted run {run_id} to active pointer v{result["version"]}.')
            )
        except VersionTokenMismatchError:
            messages.error(request, _('CAS Promotion failed: Version token mismatch / concurrency race condition.'))
        except StagingValidationNotPassedError:
            messages.error(request, _('Promotion rejected: Staging validation gate has not passed.'))
        except Exception as e:
            logger.exception("Promotion error")
            messages.error(request, _(f'Error promoting run: {e}'))

        return HttpResponseRedirect(reverse('admin:agent_runtime_knowledge_dashboard'))

    def rollback_view(self, request):
        """Executes sub-second rollback to a previous run."""
        if request.method != 'POST':
            return HttpResponseBadRequest(_('Only POST method allowed'))

        scope = request.POST.get('scope', 'global')
        target_run_id = request.POST.get('target_run_id')
        if not target_run_id:
            messages.error(request, _('Target run ID required for rollback.'))
            return HttpResponseRedirect(reverse('admin:agent_runtime_knowledge_dashboard'))

        try:
            result = CASPromotionService.rollback_pointer(scope=scope, target_run_id=target_run_id)
            messages.warning(
                request,
                _(f'Emergency Rollback successful in {result["latency_ms"]:.2f}ms to run {target_run_id} (pointer v{result["version"]}).')
            )
        except Exception as e:
            logger.exception("Rollback error")
            messages.error(request, _(f'Rollback failed: {e}'))

        return HttpResponseRedirect(reverse('admin:agent_runtime_knowledge_dashboard'))

    # Display Helpers
    @admin.display(description=_('Run ID'))
    def id_short(self, obj):
        return str(obj.id)[:8] + '...'

    @admin.display(description=_('Slot'))
    def slot_badge(self, obj):
        color = '#1D4ED8' if obj.slot == IndexSlot.BLUE else '#15803D'
        bg = '#EFF6FF' if obj.slot == IndexSlot.BLUE else '#F0FDF4'
        return format_html(
            '<span style="background:{}; color:{}; padding:2px 8px; border-radius:12px; font-weight:600; font-size:11px;">{}</span>',
            bg, color, obj.slot
        )

    @admin.display(description=_('Status'))
    def status_badge(self, obj):
        colors = {
            IndexRunStatus.ACTIVE: ('#F0FDF4', '#15803D'),
            IndexRunStatus.BUILDING: ('#EFF6FF', '#1D4ED8'),
            IndexRunStatus.VALIDATING: ('#F3E8FF', '#7E22CE'),
            IndexRunStatus.RETIRED: ('#F8FAFC', '#64748B'),
            IndexRunStatus.ROLLBACK: ('#FFFBEB', '#B45309'),
            IndexRunStatus.FAILED: ('#FEF2F2', '#B91C1C'),
        }
        bg, text = colors.get(obj.status, ('#F1F5F9', '#475569'))
        return format_html(
            '<span style="background:{}; color:{}; padding:2px 8px; border-radius:12px; font-weight:600; font-size:11px;">{}</span>',
            bg, text, obj.status
        )

    @admin.display(description=_('Chunks'))
    def chunks_count(self, obj):
        return obj.chunks.count()

    @admin.display(description=_('Entities'))
    def entities_count(self, obj):
        return obj.entities.count()

    @admin.display(description=_('Relations'))
    def relations_count(self, obj):
        return obj.relations.count()
