from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from agent_runtime.api.cockpit import SidecarHealthCheckView
from agent_runtime.api.governance import GovernanceReconciliationView
from agent_runtime.api.ingress import (
    ActionProposalListView,
    AgentRunDetailView,
    AgentRunIngressView,
)
from agent_runtime.api.internal import SidecarProposalIngressView

app_name = 'agent_runtime'

urlpatterns = [
    # Ingress boundary (Client / Webhook)
    path('api/v1/agent-runs', csrf_exempt(AgentRunIngressView.as_view()), name='agent_run_create'),
    path('api/v1/agent-runs/<uuid:run_id>', AgentRunDetailView.as_view(), name='agent_run_detail'),
    path('api/v1/proposals', ActionProposalListView.as_view(), name='action_proposal_list'),

    # Internal Sidecar boundary (LangGraph sidecar - INVAR-02)
    path('internal/v1/agent-runs/<uuid:run_id>/proposal', csrf_exempt(SidecarProposalIngressView.as_view()), name='sidecar_proposal'),

    # Governance & Reconciliation boundary (INVAR-05)
    path('api/v1/governance/<uuid:proposal_id>/reconcile', csrf_exempt(GovernanceReconciliationView.as_view()), name='governance_reconcile'),

    # Admin Cockpit Monitoring boundary (WP7)
    path('api/v1/cockpit/sidecar-health', SidecarHealthCheckView.as_view(), name='cockpit_sidecar_health'),
]
