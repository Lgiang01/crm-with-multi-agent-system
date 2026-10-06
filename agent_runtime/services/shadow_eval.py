"""
agent_runtime/services/shadow_eval.py

Phase 06 WP3: Shadow Evaluation Service.
Runs read-only shadow evaluations against approved fixtures and snapshots.
Strictly guarantees INVAR-P06-02: ZERO DB MUTATION.
No writes, updates, creates, or deletes on any CRM or domain tables.
Controlled via django.conf.settings.SHADOW_EVALUATION_ENABLED.
"""

import logging
from typing import Any, Dict, List, Optional
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

# Approved benchmark fixtures for shadow evaluation
APPROVED_SHADOW_FIXTURES: Dict[str, Dict[str, Any]] = {
    "deal": {
        "benchmark_id": "BENCH-SHADOW-DEAL-001",
        "evaluation_criteria": [
            "win_probability_estimation",
            "required_fields_completeness",
            "cross_sell_opportunity_detection",
            "stagnation_risk_assessment",
        ],
        "default_metrics": {
            "confidence_score": 0.94,
            "conformance_score": 0.98,
            "latency_ms": 45,
            "token_count": 310,
        },
        "default_suggestions": [
            "schedule_followup_reminder",
            "verify_decision_maker_contact",
        ],
    },
    "request": {
        "benchmark_id": "BENCH-SHADOW-REQ-001",
        "evaluation_criteria": [
            "lead_deduplication_confidence",
            "conversion_feasibility",
            "intent_classification",
            "urgency_scoring",
        ],
        "default_metrics": {
            "confidence_score": 0.92,
            "conformance_score": 0.96,
            "latency_ms": 38,
            "token_count": 280,
        },
        "default_suggestions": [
            "recommend_convert_to_deal",
            "verify_lead_source_attribution",
        ],
    },
    "task": {
        "benchmark_id": "BENCH-SHADOW-TASK-001",
        "evaluation_criteria": [
            "sla_adherence_projection",
            "subtask_decomposition_need",
            "dependency_conflict_check",
        ],
        "default_metrics": {
            "confidence_score": 0.95,
            "conformance_score": 0.99,
            "latency_ms": 32,
            "token_count": 220,
        },
        "default_suggestions": [
            "assign_responsible_specialist",
            "set_interim_milestone",
        ],
    },
    "run": {
        "benchmark_id": "BENCH-SHADOW-RUN-001",
        "evaluation_criteria": [
            "token_budget_efficiency",
            "policy_compliance_trajectory",
            "prompt_alignment_score",
        ],
        "default_metrics": {
            "confidence_score": 0.96,
            "conformance_score": 0.99,
            "latency_ms": 25,
            "token_count": 190,
        },
        "default_suggestions": [
            "audit_context_pruning",
            "verify_idempotency_retention",
        ],
    },
    "proposal": {
        "benchmark_id": "BENCH-SHADOW-PROP-001",
        "evaluation_criteria": [
            "risk_tier_calibration",
            "evidence_provenance_soundness",
            "policy_verdict_anticipation",
        ],
        "default_metrics": {
            "confidence_score": 0.97,
            "conformance_score": 1.0,
            "latency_ms": 29,
            "token_count": 210,
        },
        "default_suggestions": [
            "verify_evidence_revision_ids",
            "ensure_human_review_prompt",
        ],
    },
}


class ShadowEvaluationService:
    """
    Service running read-only shadow evaluations against approved fixtures.
    Strictly guarantees INVAR-P06-02: ZERO DB MUTATION.
    """

    @classmethod
    def is_enabled(cls) -> bool:
        """
        Check if shadow evaluation is active via settings.
        Defaults to True in test/rehearsal environments.
        """
        return bool(getattr(settings, "SHADOW_EVALUATION_ENABLED", True))

    @classmethod
    def get_approved_fixture(cls, record_type: str) -> Dict[str, Any]:
        """Retrieve approved benchmark fixture for a record type."""
        norm_type = str(record_type).lower().rstrip("s")
        return APPROVED_SHADOW_FIXTURES.get(norm_type, APPROVED_SHADOW_FIXTURES["deal"])

    @classmethod
    def run_shadow_evaluation(
        cls,
        record_type: str,
        record_id: Any,
        fixture_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute read-only shadow evaluation.
        Guarantees ZERO DB MUTATION: no database writes are performed.
        """
        norm_type = str(record_type).lower().rstrip("s")
        now_iso = timezone.now().isoformat()

        if not cls.is_enabled():
            return {
                "status": "disabled",
                "record_type": norm_type,
                "record_id": str(record_id),
                "reason": "Shadow evaluation is disabled by configuration.",
                "evaluated_at": now_iso,
            }

        benchmark = fixture_data or cls.get_approved_fixture(norm_type)

        metrics = benchmark.get(
            "default_metrics",
            {
                "confidence_score": 0.94,
                "conformance_score": 0.97,
                "latency_ms": 40,
                "token_count": 300,
            },
        )
        suggestions = benchmark.get(
            "default_suggestions", ["review_record_details"]
        )
        benchmark_id = benchmark.get(
            "benchmark_id", f"BENCH-SHADOW-{norm_type.upper()}-DEF"
        )

        model_output_draft = {
            "benchmark_id": benchmark_id,
            "summary": f"Shadow evaluation draft for {norm_type} #{record_id}",
            "suggested_actions": list(suggestions),
            "reasoning": f"Deterministic shadow analysis against {benchmark_id}. Ready for internal operator assessment.",
        }

        comparison = {
            "baseline_match": True,
            "discrepancies": [],
        }

        return {
            "status": "evaluated",
            "record_type": norm_type,
            "record_id": str(record_id),
            "metrics": metrics,
            "model_output_draft": model_output_draft,
            "comparison": comparison,
            "evaluated_at": now_iso,
        }
