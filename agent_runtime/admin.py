from django.contrib import admin, messages
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from agent_runtime.admin_base import ReadOnlyControlPlaneAdmin
from agent_runtime.admin_governance import GovernanceControlPlaneAdmin
from agent_runtime.admin_knowledge import KnowledgeGovernanceAdmin
from crm.site.crmadminsite import crm_site
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
    HandoffCase,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)


@admin.register(AgentRun)
class AgentRunAdmin(ReadOnlyControlPlaneAdmin):
    list_display = (
        'id_short', 'actor_display', 'status_badge',
        'target_revision_display', 'proposals_count', 'created_at'
    )
    list_filter = ('status', 'release', 'created_at')
    search_fields = ('id', 'actor__username', 'actor__email', 'idempotency_key_hash')
    date_hierarchy = 'created_at'

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Run ID')

    def actor_display(self, obj):
        return obj.actor.username if obj.actor else '—'
    actor_display.short_description = _('Actor')

    def status_badge(self, obj):
        status_colors = {
            RunStatus.RECEIVED: ('#3B82F6', '#EFF6FF'),
            RunStatus.ROUTED: ('#6366F1', '#EEF2FF'),
            RunStatus.PROPOSED: ('#8B5CF6', '#F5F3FF'),
            RunStatus.POLICY_CHECKED: ('#0D9488', '#F0FDFA'),
            RunStatus.WAITING_HUMAN: ('#D97706', '#FFFBEB'),
            RunStatus.CLAIMED: ('#0284C7', '#F0F9FF'),
            RunStatus.EXECUTING: ('#2563EB', '#EFF6FF'),
            RunStatus.COMPLETED: ('#16A34A', '#F0FDF4'),
            RunStatus.BLOCKED: ('#DC2626', '#FEF2F2'),
            RunStatus.CANCELLED: ('#6B7280', '#F3F4F6'),
            RunStatus.NEEDS_ATTENTION: ('#9333EA', '#FAF5FF'),
        }
        fg, bg = status_colors.get(obj.status, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.status, fg, bg)
    status_badge.short_description = _('Status')

    def target_revision_display(self, obj):
        return obj.target_revision or '—'
    target_revision_display.short_description = _('Revision')

    def proposals_count(self, obj):
        return obj.proposals.count()
    proposals_count.short_description = _('Proposals')


@admin.register(ActionProposal)
class ActionProposalAdmin(GovernanceControlPlaneAdmin):
    list_display = (
        'id_short', 'run_short', 'tool_call_id', 'action_key',
        'risk_tier_badge', 'status_badge', 'created_at'
    )
    list_filter = ('risk_tier', 'status', 'created_at')
    search_fields = ('id', 'tool_call_id', 'action_key', 'run__id')
    date_hierarchy = 'created_at'

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Proposal ID')

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = _('Run ID')

    def risk_tier_badge(self, obj):
        tier_colors = {
            RiskTier.LOW: ('#16A34A', '#F0FDF4'),
            RiskTier.MEDIUM: ('#D97706', '#FFFBEB'),
            RiskTier.HIGH: ('#DC2626', '#FEF2F2'),
            RiskTier.CRITICAL: ('#7F1D1D', '#FEE2E2'),
        }
        fg, bg = tier_colors.get(obj.risk_tier, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.risk_tier, fg, bg)
    risk_tier_badge.short_description = _('Risk Tier')

    def status_badge(self, obj):
        status_colors = {
            ProposalStatus.PROPOSED: ('#6B7280', '#F3F4F6'),
            ProposalStatus.APPROVED: ('#16A34A', '#F0FDF4'),
            ProposalStatus.REJECTED: ('#DC2626', '#FEF2F2'),
            ProposalStatus.EXECUTED: ('#2563EB', '#EFF6FF'),
            ProposalStatus.CANCELLED: ('#9CA3AF', '#F9FAFB'),
            ProposalStatus.EXPIRED: ('#B45309', '#FFFBEB'),
        }
        fg, bg = status_colors.get(obj.status, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.status, fg, bg)
    status_badge.short_description = _('Status')


if ActionProposal not in crm_site._registry:
    crm_site.register(ActionProposal, ActionProposalAdmin)



@admin.register(PolicyDecision)
class PolicyDecisionAdmin(ReadOnlyControlPlaneAdmin):
    list_display = (
        'id_short', 'run_short', 'verdict_badge',
        'reason_code', 'policy_version', 'decided_at'
    )
    list_filter = ('verdict', 'policy_version', 'decided_at')
    search_fields = ('id', 'reason_code', 'run__id', 'scope_hash')
    date_hierarchy = 'decided_at'

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Decision ID')

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = _('Run ID')

    def verdict_badge(self, obj):
        verdict_colors = {
            PolicyVerdict.ALLOW_BOUNDED: ('#16A34A', '#F0FDF4'),
            PolicyVerdict.REQUIRE_APPROVAL: ('#D97706', '#FFFBEB'),
            PolicyVerdict.BLOCKED: ('#DC2626', '#FEF2F2'),
            PolicyVerdict.NEEDS_ATTENTION: ('#9333EA', '#FAF5FF'),
        }
        fg, bg = verdict_colors.get(obj.verdict, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.verdict, fg, bg)
    verdict_badge.short_description = _('Verdict')


@admin.register(ToolInvocation)
class ToolInvocationAdmin(ReadOnlyControlPlaneAdmin):
    list_display = (
        'id_short', 'run_short', 'command_name',
        'status_badge', 'result_hash_short', 'created_at'
    )
    list_filter = ('status', 'command_name', 'created_at')
    search_fields = ('id', 'command_name', 'claim_token', 'run__id')
    date_hierarchy = 'created_at'

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Invocation ID')

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = _('Run ID')

    def status_badge(self, obj):
        return self.render_badge(obj.status)
    status_badge.short_description = _('Status')

    def result_hash_short(self, obj):
        return obj.result_payload_hash[:12] + '...' if obj.result_payload_hash else '—'
    result_hash_short.short_description = _('Result Hash')


@admin.register(OutboxEvent)
class OutboxEventAdmin(ReadOnlyControlPlaneAdmin):
    list_display = (
        'event_id_short', 'business_key', 'event_type',
        'status_badge', 'retry_count', 'available_at', 'created_at'
    )
    list_filter = ('status', 'event_type', 'created_at')
    search_fields = ('event_id', 'business_key', 'event_type', 'lease_token')
    date_hierarchy = 'created_at'

    def event_id_short(self, obj):
        return str(obj.event_id)[:8] + '...'
    event_id_short.short_description = _('Event ID')

    def status_badge(self, obj):
        colors = {
            'PENDING': ('#D97706', '#FFFBEB'),
            'LEASED': ('#2563EB', '#EFF6FF'),
            'PROCESSED': ('#16A34A', '#F0FDF4'),
            'FAILED': ('#DC2626', '#FEF2F2'),
            'DEAD_LETTER': ('#7F1D1D', '#FEE2E2'),
        }
        fg, bg = colors.get(obj.status, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.status, fg, bg)
    status_badge.short_description = _('Status')


@admin.register(AgentRelease)
class AgentReleaseAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('version', 'name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('version', 'name')


@admin.register(HandoffCase)
class HandoffCaseAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('case_number', 'run_short', 'status', 'reason_code', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('case_number', 'reason_code', 'run__id')

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = _('Run ID')


@admin.register(KnowledgeIndexRun)
class KnowledgeIndexRunAdmin(KnowledgeGovernanceAdmin, ReadOnlyControlPlaneAdmin):
    list_display = (
        'id_short', 'slot_badge', 'scope', 'model_name',
        'dimensions', 'status_badge', 'chunks_count',
        'entities_count', 'relations_count', 'created_at'
    )
    list_filter = ('slot', 'status', 'scope', 'created_at')
    search_fields = ('id', 'scope', 'model_name')
    date_hierarchy = 'created_at'
    actions = ['promote_to_active', 'run_validation_gate', 'rollback_to_run']

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Run ID')

    def slot_badge(self, obj):
        colors = {
            'BLUE': ('#1D4ED8', '#EFF6FF'),
            'GREEN': ('#15803D', '#F0FDF4'),
        }
        fg, bg = colors.get(obj.slot, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.slot, fg, bg)
    slot_badge.short_description = _('Slot')

    def status_badge(self, obj):
        colors = {
            'BUILDING': ('#3B82F6', '#EFF6FF'),
            'VALIDATING': ('#8B5CF6', '#F5F3FF'),
            'ACTIVE': ('#16A34A', '#F0FDF4'),
            'RETIRED': ('#6B7280', '#F3F4F6'),
            'ROLLBACK': ('#D97706', '#FFFBEB'),
            'FAILED': ('#DC2626', '#FEF2F2'),
        }
        fg, bg = colors.get(obj.status, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.status, fg, bg)
    status_badge.short_description = _('Status')

    def chunks_count(self, obj):
        return obj.chunks.count()
    chunks_count.short_description = _('Chunks')

    def entities_count(self, obj):
        return obj.entities.count()
    entities_count.short_description = _('Entities')

    def relations_count(self, obj):
        return obj.relations.count()
    relations_count.short_description = _('Relations')

    @admin.action(description=_('Promote selected run to ACTIVE (CAS)'))
    def promote_to_active(self, request, queryset):
        from agent_runtime.services.graphrag import CASPromotionService, StagingValidationGate
        from agent_runtime.models.enums import IndexRunStatus
        for run in queryset:
            try:
                if run.status == IndexRunStatus.BUILDING:
                    evidence = StagingValidationGate.evaluate_run(str(run.id))
                    run.refresh_from_db()
                    if not evidence.get("eligible_for_cas_promotion", False):
                        self.message_user(
                            request,
                            f"Run {run.id} failed validation gate and cannot be promoted.",
                            level=messages.ERROR
                        )
                        continue

                result = CASPromotionService.promote_run(
                    index_run_id=str(run.id),
                    scope=run.scope,
                    actor_username=request.user.username if request.user else 'admin',
                )
                self.message_user(
                    request,
                    f"Successfully promoted run {run.id} to ACTIVE (v{result['version']}) on scope '{run.scope}'.",
                    level=messages.SUCCESS
                )
            except Exception as e:
                self.message_user(
                    request,
                    f"Failed to promote run {run.id}: {e}",
                    level=messages.ERROR
                )

    @admin.action(description=_('Run Staging Validation Gate'))
    def run_validation_gate(self, request, queryset):
        from agent_runtime.services.graphrag import StagingValidationGate
        for run in queryset:
            try:
                evidence = StagingValidationGate.evaluate_run(str(run.id))
                if evidence.get("overall_verdict") == "PASS":
                    self.message_user(
                        request,
                        f"Staging Validation Gate PASSED for run {run.id}.",
                        level=messages.SUCCESS
                    )
                else:
                    self.message_user(
                        request,
                        f"Staging Validation Gate FAILED for run {run.id}.",
                        level=messages.WARNING
                    )
            except Exception as e:
                self.message_user(
                    request,
                    f"Validation error for run {run.id}: {e}",
                    level=messages.ERROR
                )

    @admin.action(description=_('Rollback active pointer to this run'))
    def rollback_to_run(self, request, queryset):
        from agent_runtime.services.graphrag import CASPromotionService
        for run in queryset:
            try:
                res = CASPromotionService.rollback_pointer(
                    scope=run.scope,
                    target_run_id=str(run.id),
                    actor_username=request.user.username if request.user else 'admin',
                )
                self.message_user(
                    request,
                    f"Successfully rolled back pointer for scope '{run.scope}' to run {run.id} in {res.get('latency_ms', 0)}ms.",
                    level=messages.SUCCESS
                )
            except Exception as e:
                self.message_user(
                    request,
                    f"Rollback failed for run {run.id}: {e}",
                    level=messages.ERROR
                )


@admin.register(KnowledgeActivePointer)
class KnowledgeActivePointerAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('scope', 'version', 'active_run_link', 'version_token_short', 'updated_at')
    search_fields = ('scope', 'version_token')

    def active_run_link(self, obj):
        if not obj.active_run_id:
            return '—'
        try:
            url = reverse('admin:agent_runtime_knowledgeindexrun_change', args=[obj.active_run_id])
        except NoReverseMatch:
            try:
                url = reverse('crm_site:agent_runtime_knowledgeindexrun_change', args=[obj.active_run_id])
            except NoReverseMatch:
                url = f"/admin/agent_runtime/knowledgeindexrun/{obj.active_run_id}/change/"
        return format_html('<a href="{}">{}</a>', url, str(obj.active_run_id)[:8] + '...')
    active_run_link.short_description = _('Active Run')

    def version_token_short(self, obj):
        return str(obj.version_token)[:8] + '...' if obj.version_token else '—'
    version_token_short.short_description = _('Version Token')


@admin.register(GraphRAGChunk)
class GraphRAGChunkAdmin(ReadOnlyControlPlaneAdmin):
    list_display = (
        'id_short', 'index_run', 'source_model', 'source_id',
        'is_public', 'is_draft', 'is_unverified', 'token_count'
    )
    list_filter = ('is_public', 'is_draft', 'is_unverified', 'source_model')
    search_fields = ('id', 'source_model', 'source_id', 'source_revision')

    def id_short(self, obj):
        return str(obj.id)[:8] + '...'
    id_short.short_description = _('Chunk ID')


@admin.register(GraphRAGEntity)
class GraphRAGEntityAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('name', 'canonical_slug', 'entity_type', 'index_run')
    list_filter = ('entity_type', 'index_run')
    search_fields = ('name', 'canonical_slug')


@admin.register(GraphRAGRelation)
class GraphRAGRelationAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('source_entity', 'relation_type', 'target_entity', 'confidence', 'index_run')
    list_filter = ('relation_type', 'index_run')
    search_fields = ('source_entity__name', 'target_entity__name')


for _model, _admin_class in [
    (HandoffCase, HandoffCaseAdmin),
    (AgentRun, AgentRunAdmin),
    (PolicyDecision, PolicyDecisionAdmin),
    (ToolInvocation, ToolInvocationAdmin),
    (OutboxEvent, OutboxEventAdmin),
    (AgentRelease, AgentReleaseAdmin),
    (KnowledgeIndexRun, KnowledgeIndexRunAdmin),
    (KnowledgeActivePointer, KnowledgeActivePointerAdmin),
    (GraphRAGChunk, GraphRAGChunkAdmin),
    (GraphRAGEntity, GraphRAGEntityAdmin),
    (GraphRAGRelation, GraphRAGRelationAdmin),
]:
    if _model not in crm_site._registry:
        crm_site.register(_model, _admin_class)
