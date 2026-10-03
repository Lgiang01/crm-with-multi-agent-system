from django.contrib import admin
from django.utils.html import format_html

from agent_runtime.admin_base import ReadOnlyControlPlaneAdmin
from agent_runtime.admin_governance import GovernanceControlPlaneAdmin
from crm.site.crmadminsite import crm_site
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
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
    id_short.short_description = 'Run ID'

    def actor_display(self, obj):
        return obj.actor.username if obj.actor else '—'
    actor_display.short_description = 'Actor'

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
    status_badge.short_description = 'Status'

    def target_revision_display(self, obj):
        return obj.target_revision or '—'
    target_revision_display.short_description = 'Revision'

    def proposals_count(self, obj):
        return obj.proposals.count()
    proposals_count.short_description = 'Proposals'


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
    id_short.short_description = 'Proposal ID'

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = 'Run ID'

    def risk_tier_badge(self, obj):
        tier_colors = {
            RiskTier.LOW: ('#16A34A', '#F0FDF4'),
            RiskTier.MEDIUM: ('#D97706', '#FFFBEB'),
            RiskTier.HIGH: ('#DC2626', '#FEF2F2'),
            RiskTier.CRITICAL: ('#7F1D1D', '#FEE2E2'),
        }
        fg, bg = tier_colors.get(obj.risk_tier, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.risk_tier, fg, bg)
    risk_tier_badge.short_description = 'Risk Tier'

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
    status_badge.short_description = 'Status'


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
    id_short.short_description = 'Decision ID'

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = 'Run ID'

    def verdict_badge(self, obj):
        verdict_colors = {
            PolicyVerdict.ALLOW_BOUNDED: ('#16A34A', '#F0FDF4'),
            PolicyVerdict.REQUIRE_APPROVAL: ('#D97706', '#FFFBEB'),
            PolicyVerdict.BLOCKED: ('#DC2626', '#FEF2F2'),
            PolicyVerdict.NEEDS_ATTENTION: ('#9333EA', '#FAF5FF'),
        }
        fg, bg = verdict_colors.get(obj.verdict, ('#374151', '#F9FAFB'))
        return self.render_badge(obj.verdict, fg, bg)
    verdict_badge.short_description = 'Verdict'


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
    id_short.short_description = 'Invocation ID'

    def run_short(self, obj):
        return str(obj.run_id)[:8] + '...' if obj.run_id else '—'
    run_short.short_description = 'Run ID'

    def status_badge(self, obj):
        return self.render_badge(obj.status)
    status_badge.short_description = 'Status'

    def result_hash_short(self, obj):
        return obj.result_payload_hash[:12] + '...' if obj.result_payload_hash else '—'
    result_hash_short.short_description = 'Result Hash'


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
    event_id_short.short_description = 'Event ID'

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
    status_badge.short_description = 'Status'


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
    run_short.short_description = 'Run ID'


@admin.register(KnowledgeIndexRun)
class KnowledgeIndexRunAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('id', 'slot', 'model_name', 'dimensions', 'status', 'created_at')
    list_filter = ('slot', 'status', 'created_at')


@admin.register(KnowledgeActivePointer)
class KnowledgeActivePointerAdmin(ReadOnlyControlPlaneAdmin):
    list_display = ('scope', 'version', 'active_run', 'updated_at')
    search_fields = ('scope', 'version_token')


for _model, _admin_class in [
    (HandoffCase, HandoffCaseAdmin),
    (AgentRun, AgentRunAdmin),
    (PolicyDecision, PolicyDecisionAdmin),
    (ToolInvocation, ToolInvocationAdmin),
    (OutboxEvent, OutboxEventAdmin),
    (AgentRelease, AgentReleaseAdmin),
]:
    if _model not in crm_site._registry:
        crm_site.register(_model, _admin_class)
