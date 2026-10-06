import json
import logging
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_control_plane
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.graphrag import CitationSynthesizer, HybridRetrievalEngine

logger = logging.getLogger(__name__)


@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(require_control_plane, name='dispatch')
class GraphRAGRetrieveView(View):
    """
    POST /internal/v1/graphrag/retrieve
    Dedicated internal retrieval boundary for Agent 2 / LangGraph Sidecar and Control Plane.
    Executes hybrid vector-graph retrieval with fail-closed evidence synthesis and ACL enforcement.
    """

    def post(self, request, *args, **kwargs):
        # 1. Authentication check
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return api_error(
                code="UNAUTHENTICATED",
                message="Authentication credentials were not provided or invalid.",
                status_code=401
            )

        try:
            actor = ActorContext.from_user(user, request=request)
        except Exception as exc:
            return api_error(
                code="PERMISSION_DENIED",
                message=f"Failed to resolve ActorContext: {str(exc)}",
                status_code=403
            )

        # 2. Parse JSON payload
        try:
            body_unicode = request.body.decode('utf-8') if request.body else "{}"
            payload = json.loads(body_unicode) if body_unicode else {}
        except json.JSONDecodeError as exc:
            return api_error(
                code="INVALID_JSON",
                message=f"Request body must be valid JSON: {str(exc)}",
                status_code=400
            )

        query = payload.get('query')
        if not query or not isinstance(query, str) or not query.strip():
            return api_error(
                code="INVALID_QUERY",
                message="Field 'query' is required and must be a non-empty string.",
                status_code=400
            )

        scope = payload.get('scope', 'global')
        top_k = payload.get('top_k', 5)
        min_similarity = payload.get('min_similarity', 0.5)

        try:
            top_k = int(top_k)
            if top_k <= 0 or top_k > 50:
                top_k = 5
        except (ValueError, TypeError):
            top_k = 5

        try:
            min_similarity = float(min_similarity)
            if min_similarity < 0.0 or min_similarity > 1.0:
                min_similarity = 0.5
        except (ValueError, TypeError):
            min_similarity = 0.5

        # 3. Execute Hybrid Retrieval & Citation Synthesis
        engine = HybridRetrievalEngine()
        retrieval_context = engine.retrieve(
            query_text=query.strip(),
            actor=actor,
            scope=scope,
            top_k=top_k,
            min_similarity=min_similarity
        )

        synthesizer = CitationSynthesizer()
        synthesis = synthesizer.verify_and_synthesize(
            retrieval_context=retrieval_context,
            actor=actor
        )

        # 4. Construct response payload
        subgraph_data = {
            "nodes": [
                {
                    "entity_id": n.entity_id,
                    "name": n.name,
                    "canonical_slug": n.canonical_slug,
                    "entity_type": n.entity_type,
                    "description": n.description,
                    "depth": n.depth,
                }
                for n in retrieval_context.subgraph_nodes
            ],
            "edges": [
                {
                    "relation_id": e.relation_id,
                    "source_entity_id": e.source_entity_id,
                    "target_entity_id": e.target_entity_id,
                    "relation_type": e.relation_type,
                    "weight": e.weight,
                    "confidence": e.confidence,
                }
                for e in retrieval_context.subgraph_edges
            ]
        }

        return api_success(
            data={
                "status": synthesis.status,
                "reason_code": synthesis.reason_code,
                "citations": [c.model_dump() for c in synthesis.citations],
                "subgraph": subgraph_data,
                "active_index_run_id": retrieval_context.active_index_run_id,
                "active_version": retrieval_context.active_version,
                "execution_time_ms": round(retrieval_context.execution_time_ms, 2),
            },
            status_code=200
        )
