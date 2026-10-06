from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from agent_runtime.api.cockpit import SidecarHealthCheckView
from agent_runtime.api.governance import (
    GovernanceKnowledgePointerSwapView,
    GovernanceProposalApproveView,
    GovernanceProposalDetailView,
    GovernanceProposalListView,
    GovernanceProposalReconcileView,
    GovernanceProposalRejectView,
    GovernanceReconciliationView,
    GovernanceReleaseActionView,
)
from agent_runtime.api.ingress import (
    ActionProposalListView,
    AgentRunDetailView,
    AgentRunIngressView,
)
from agent_runtime.api.graphrag import GraphRAGRetrieveView
from agent_runtime.api.internal import SidecarProposalIngressView
from agent_runtime.api.workspace import (
    WorkspaceBootstrapView,
    WorkspaceDealsView,
    WorkspaceDetailHtmlView,
    WorkspaceDetailView,
    WorkspaceLandingView,
    WorkspaceOperatorHtmlView,
    WorkspaceRequestsView,
    WorkspaceSalesHtmlView,
)

from agent_runtime.api.operator_intake import (
    OperatorIntakeContextView,
    OperatorDedupEvaluateView,
    OperatorConversionProposeView,
)
from agent_runtime.api.sales_guidance import (
    SalesGuidanceContextView,
    SalesGuidanceQueryView,
    SalesProductRecommendationsView,
)
from agent_runtime.api.deal_guidance import (
    DealAiBriefView,
    DealCloseProposalView,
    DealNextStepDraftView,
    DealStageProposalView,
)

app_name = 'agent_runtime'

urlpatterns = [
    # Phase 06 Workspace Landing & Read-Only HTML UI (WP4)
    path('workspace', WorkspaceLandingView.as_view(), name='workspace_landing'),
    path('workspace/sales', WorkspaceSalesHtmlView.as_view(), name='workspace_sales_html'),
    path('workspace/operator', WorkspaceOperatorHtmlView.as_view(), name='workspace_operator_html'),
    path('workspace/detail/<str:record_type>/<str:record_id>', WorkspaceDetailHtmlView.as_view(), name='workspace_detail_html'),

    # Phase 06 Workspace BFF Bootstrap boundary (WP1)
    path('workspace/bootstrap', WorkspaceBootstrapView.as_view(), name='workspace_bootstrap'),
    path('api/v1/workspace/bootstrap', WorkspaceBootstrapView.as_view(), name='api_workspace_bootstrap'),

    # Phase 06 Workspace BFF Deals boundary (WP2)
    path('workspace/deals', WorkspaceDealsView.as_view(), name='workspace_deals'),
    path('api/v1/workspace/deals', WorkspaceDealsView.as_view(), name='api_workspace_deals'),

    # Phase 06 Workspace BFF Requests boundary (WP2/WP3)
    path('workspace/requests', WorkspaceRequestsView.as_view(), name='workspace_requests'),
    path('api/v1/workspace/requests', WorkspaceRequestsView.as_view(), name='api_workspace_requests'),

    # Phase 06 Workspace BFF Detail & Deep Link boundary (WP3)
    path('workspace/<str:record_type>/<str:record_id>', WorkspaceDetailView.as_view(), name='workspace_detail'),
    path('api/v1/workspace/<str:record_type>/<str:record_id>', WorkspaceDetailView.as_view(), name='api_workspace_detail'),

    # Ingress boundary (Client / Webhook)
    path('api/v1/agent-runs', csrf_exempt(AgentRunIngressView.as_view()), name='agent_run_create'),
    path('api/v1/agent-runs/<uuid:run_id>', AgentRunDetailView.as_view(), name='agent_run_detail'),
    path('api/v1/proposals', ActionProposalListView.as_view(), name='action_proposal_list'),

    # Internal Sidecar boundary (LangGraph sidecar - INVAR-02)
    path('internal/v1/agent-runs/<uuid:run_id>/proposal', csrf_exempt(SidecarProposalIngressView.as_view()), name='sidecar_proposal'),
    path('internal/v1/graphrag/retrieve', csrf_exempt(GraphRAGRetrieveView.as_view()), name='graphrag_retrieve'),

    # Phase 05 Governance Cockpit REST boundary (WP2)
    path('api/v1/governance/proposals', GovernanceProposalListView.as_view(), name='governance_proposal_list'),
    path('api/v1/governance/proposals/<uuid:proposal_id>', GovernanceProposalDetailView.as_view(), name='governance_proposal_detail'),
    path('api/v1/governance/proposals/<uuid:proposal_id>/approve', csrf_exempt(GovernanceProposalApproveView.as_view()), name='governance_proposal_approve'),
    path('api/v1/governance/proposals/<uuid:proposal_id>/reject', csrf_exempt(GovernanceProposalRejectView.as_view()), name='governance_proposal_reject'),
    path('api/v1/governance/proposals/<uuid:proposal_id>/reconcile', csrf_exempt(GovernanceProposalReconcileView.as_view()), name='governance_proposal_reconcile'),

    # Phase 03/04 backward-compatible Reconciliation boundary (INVAR-05)
    path('api/v1/governance/<uuid:proposal_id>/reconcile', csrf_exempt(GovernanceReconciliationView.as_view()), name='governance_reconcile'),

    # Phase 05 Release & Knowledge Pointer CAS Control boundary (WP5/WP2)
    path('api/v1/governance/releases/<uuid:release_id>/<str:action>', csrf_exempt(GovernanceReleaseActionView.as_view()), name='governance_release_action'),
    path('api/v1/governance/knowledge-pointers/swap', csrf_exempt(GovernanceKnowledgePointerSwapView.as_view()), name='governance_knowledge_pointer_swap'),

    # Admin Cockpit Monitoring boundary (WP7)
    path('api/v1/cockpit/sidecar-health', SidecarHealthCheckView.as_view(), name='cockpit_sidecar_health'),

    # Phase 08 Operator Intake, Dedup & Conversion boundary (WP3)
    path('api/v1/operator/intake/context', OperatorIntakeContextView.as_view(), name='operator_intake_context'),
    path('api/operator/intake/context/', OperatorIntakeContextView.as_view(), name='operator_intake_context_alias'),
    path('api/v1/operator/dedup/evaluate', OperatorDedupEvaluateView.as_view(), name='operator_dedup_evaluate'),
    path('api/operator/dedup/evaluate/', OperatorDedupEvaluateView.as_view(), name='operator_dedup_evaluate_alias'),
    path('api/v1/operator/conversion/propose', OperatorConversionProposeView.as_view(), name='operator_conversion_propose'),
    path('api/operator/conversion/propose/', OperatorConversionProposeView.as_view(), name='operator_conversion_propose_alias'),

    # Phase 09 Cited Sales Guidance REST boundary (WP4)
    path('sales/guidance/query', SalesGuidanceQueryView.as_view(), name='sales_guidance_query'),
    path('api/v1/sales/guidance/query', SalesGuidanceQueryView.as_view(), name='api_sales_guidance_query'),
    path('sales/guidance/recommendations', SalesProductRecommendationsView.as_view(), name='sales_guidance_recommendations'),
    path('api/v1/sales/guidance/recommendations', SalesProductRecommendationsView.as_view(), name='api_sales_guidance_recommendations'),
    path('sales/guidance/context', SalesGuidanceContextView.as_view(), name='sales_guidance_context'),
    path('api/v1/sales/guidance/context', SalesGuidanceContextView.as_view(), name='api_sales_guidance_context'),

    # Phase 10 Deal Guidance REST & BFF boundary (WP4)
    path('deals/<int:deal_id>/ai-brief', DealAiBriefView.as_view(), name='deal_ai_brief'),
    path('deals/<int:deal_id>/ai-brief/', DealAiBriefView.as_view(), name='deal_ai_brief_slash'),
    path('api/v1/deals/<int:deal_id>/ai-brief', DealAiBriefView.as_view(), name='api_deal_ai_brief'),
    path('api/v1/deals/<int:deal_id>/ai-brief/', DealAiBriefView.as_view(), name='api_deal_ai_brief_slash'),

    path('deals/<int:deal_id>/next-step-drafts', csrf_exempt(DealNextStepDraftView.as_view()), name='deal_next_step_drafts'),
    path('deals/<int:deal_id>/next-step-drafts/', csrf_exempt(DealNextStepDraftView.as_view()), name='deal_next_step_drafts_slash'),
    path('api/v1/deals/<int:deal_id>/next-step-drafts', csrf_exempt(DealNextStepDraftView.as_view()), name='api_deal_next_step_drafts'),
    path('api/v1/deals/<int:deal_id>/next-step-drafts/', csrf_exempt(DealNextStepDraftView.as_view()), name='api_deal_next_step_drafts_slash'),

    path('deals/<int:deal_id>/stage-proposals', csrf_exempt(DealStageProposalView.as_view()), name='deal_stage_proposals'),
    path('deals/<int:deal_id>/stage-proposals/', csrf_exempt(DealStageProposalView.as_view()), name='deal_stage_proposals_slash'),
    path('api/v1/deals/<int:deal_id>/stage-proposals', csrf_exempt(DealStageProposalView.as_view()), name='api_deal_stage_proposals'),
    path('api/v1/deals/<int:deal_id>/stage-proposals/', csrf_exempt(DealStageProposalView.as_view()), name='api_deal_stage_proposals_slash'),

    path('deals/<int:deal_id>/close-proposals', csrf_exempt(DealCloseProposalView.as_view()), name='deal_close_proposals'),
    path('deals/<int:deal_id>/close-proposals/', csrf_exempt(DealCloseProposalView.as_view()), name='deal_close_proposals_slash'),
    path('api/v1/deals/<int:deal_id>/close-proposals', csrf_exempt(DealCloseProposalView.as_view()), name='api_deal_close_proposals'),
    path('api/v1/deals/<int:deal_id>/close-proposals/', csrf_exempt(DealCloseProposalView.as_view()), name='api_deal_close_proposals_slash'),

    # Phase 10 Governance Dual-Approval & Rejection Aliases
    path('proposals/<uuid:proposal_id>/approve', csrf_exempt(GovernanceProposalApproveView.as_view()), name='proposal_approve_alias'),
    path('proposals/<uuid:proposal_id>/approve/', csrf_exempt(GovernanceProposalApproveView.as_view()), name='proposal_approve_alias_slash'),
    path('proposals/<uuid:proposal_id>/reject', csrf_exempt(GovernanceProposalRejectView.as_view()), name='proposal_reject_alias'),
    path('proposals/<uuid:proposal_id>/reject/', csrf_exempt(GovernanceProposalRejectView.as_view()), name='proposal_reject_alias_slash'),
    path('api/v1/governance/proposals/<uuid:proposal_id>/approve/', csrf_exempt(GovernanceProposalApproveView.as_view()), name='governance_proposal_approve_slash'),
    path('api/v1/governance/proposals/<uuid:proposal_id>/reject/', csrf_exempt(GovernanceProposalRejectView.as_view()), name='governance_proposal_reject_slash'),
]
