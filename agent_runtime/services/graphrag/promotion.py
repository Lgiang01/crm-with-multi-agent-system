import logging
import time
import uuid
from typing import Any, Dict, Optional
from django.db import transaction

from agent_runtime.models.enums import IndexRunStatus, OutboxStatus
from agent_runtime.models.knowledge_index import KnowledgeActivePointer, KnowledgeIndexRun
from agent_runtime.services.release_control import VersionTokenMismatchError

logger = logging.getLogger(__name__)


class StagingValidationNotPassedError(ValueError):
    """Raised when an index run attempts promotion without passing Staging Validation Gate."""
    pass


class CASPromotionService:
    """
    Compare-And-Swap (CAS) Atomic Promotion and Sub-second Rollback Service
    for GraphRAG KnowledgeIndexRun and KnowledgeActivePointer.
    """

    @classmethod
    def promote_run(
        cls,
        index_run_id: str,
        scope: str = 'global',
        expected_version_token: Optional[str] = None,
        actor_username: str = 'system',
    ) -> Dict[str, Any]:
        """
        Atomically promotes a KnowledgeIndexRun from VALIDATING to ACTIVE status.
        Swaps the KnowledgeActivePointer using CAS on expected_version_token.
        Transitions the previous run to RETIRED status.
        """
        with transaction.atomic():
            # 1. Lock the active pointer for this scope
            pointer = (
                KnowledgeActivePointer.objects.select_for_update()
                .filter(scope=scope)
                .first()
            )

            # 2. Lock the target index run
            try:
                target_run = (
                    KnowledgeIndexRun.objects.select_for_update()
                    .get(id=index_run_id)
                )
            except KnowledgeIndexRun.DoesNotExist:
                raise LookupError(f"KnowledgeIndexRun with ID '{index_run_id}' does not exist.")

            # 3. Verify validation gate requirements
            if target_run.status != IndexRunStatus.VALIDATING:
                raise StagingValidationNotPassedError(
                    f"Index run {target_run.id} is in status '{target_run.status}'. "
                    f"Only runs in '{IndexRunStatus.VALIDATING}' status can be promoted."
                )

            # Check if pointer doesn't exist yet (Bootstrap first promotion)
            if pointer is None:
                new_token = str(uuid.uuid4())
                pointer = KnowledgeActivePointer.objects.create(
                    scope=scope,
                    active_run=target_run,
                    version_token=new_token,
                    version=1,
                )
                target_run.status = IndexRunStatus.ACTIVE
                target_run.save(update_fields=['status'])

                cls._emit_outbox_event(
                    event_type="governance.knowledge_pointer_promoted",
                    payload={
                        "scope": scope,
                        "previous_run_id": None,
                        "active_run_id": str(target_run.id),
                        "version": pointer.version,
                        "version_token": new_token,
                        "promoted_by": actor_username,
                    }
                )

                return {
                    "success": True,
                    "scope": scope,
                    "active_run_id": str(target_run.id),
                    "version": pointer.version,
                    "new_version_token": new_token,
                }

            # 4. CAS Check if expected_version_token is supplied
            if expected_version_token is not None:
                if str(pointer.version_token) != str(expected_version_token):
                    raise VersionTokenMismatchError(
                        f"CAS Version Token mismatch for scope '{scope}'. "
                        f"Expected '{expected_version_token}', found '{pointer.version_token}'. "
                        "Another concurrent process updated the pointer first."
                    )

            previous_run = pointer.active_run
            new_version_token = str(uuid.uuid4())

            # 5. Atomic pointer swap
            pointer.active_run = target_run
            pointer.version_token = new_version_token
            pointer.version += 1
            pointer.save(update_fields=['active_run', 'version_token', 'version', 'updated_at'])

            # 6. Status transitions
            target_run.status = IndexRunStatus.ACTIVE
            target_run.save(update_fields=['status'])

            if previous_run and previous_run.id != target_run.id:
                previous_run.status = IndexRunStatus.RETIRED
                previous_run.save(update_fields=['status'])

            # 7. Emit outbox event
            cls._emit_outbox_event(
                event_type="governance.knowledge_pointer_promoted",
                payload={
                    "scope": scope,
                    "previous_run_id": str(previous_run.id) if previous_run else None,
                    "active_run_id": str(target_run.id),
                    "version": pointer.version,
                    "new_version_token": new_version_token,
                    "promoted_by": actor_username,
                }
            )

            logger.info(
                f"[CAS Promotion Success] Scope '{scope}' -> v{pointer.version}, "
                f"Active Run {target_run.id}"
            )

            return {
                "success": True,
                "scope": scope,
                "active_run_id": str(target_run.id),
                "previous_run_id": str(previous_run.id) if previous_run else None,
                "version": pointer.version,
                "new_version_token": new_version_token,
            }

    @classmethod
    def rollback_pointer(
        cls,
        scope: str,
        target_run_id: str,
        actor_username: str = 'system',
    ) -> Dict[str, Any]:
        """
        Executes emergency sub-100ms rollback of an active knowledge pointer.
        Swaps pointer to target_run_id (ACTIVE) and marks the superseded run as ROLLBACK.
        """
        start_time = time.perf_counter()

        with transaction.atomic():
            pointer = (
                KnowledgeActivePointer.objects.select_for_update()
                .filter(scope=scope)
                .first()
            )
            if pointer is None:
                raise LookupError(f"KnowledgeActivePointer with scope '{scope}' not found.")

            try:
                target_run = (
                    KnowledgeIndexRun.objects.select_for_update()
                    .get(id=target_run_id)
                )
            except KnowledgeIndexRun.DoesNotExist:
                raise LookupError(f"KnowledgeIndexRun with ID '{target_run_id}' not found.")

            previous_run = pointer.active_run
            new_version_token = str(uuid.uuid4())

            pointer.active_run = target_run
            pointer.version_token = new_version_token
            pointer.version += 1
            pointer.save(update_fields=['active_run', 'version_token', 'version', 'updated_at'])

            target_run.status = IndexRunStatus.ACTIVE
            target_run.save(update_fields=['status'])

            # Transition previously active run to ROLLBACK status
            if previous_run and previous_run.id != target_run.id:
                previous_run.status = IndexRunStatus.ROLLBACK
                previous_run.save(update_fields=['status'])

            cls._emit_outbox_event(
                event_type="governance.knowledge_pointer_rolled_back",
                payload={
                    "scope": scope,
                    "from_run_id": str(previous_run.id) if previous_run else None,
                    "to_run_id": str(target_run.id),
                    "version": pointer.version,
                    "new_version_token": new_version_token,
                    "actor": actor_username,
                }
            )

        duration_ms = (time.perf_counter() - start_time) * 1000.0

        return {
            "success": True,
            "scope": scope,
            "active_run_id": str(target_run.id),
            "previous_run_id": str(previous_run.id) if previous_run else None,
            "version": pointer.version,
            "new_version_token": new_version_token,
            "latency_ms": round(duration_ms, 2),
        }

    @staticmethod
    def _emit_outbox_event(event_type: str, payload: Dict[str, Any]) -> None:
        """Helper to create OutboxEvent if the model is available."""
        try:
            from agent_runtime.models.outbox_event import OutboxEvent
            from agent_runtime.ledger.idempotency import canonical_json_hash

            business_key = f"knowledge_pointer:{payload.get('scope')}:{payload.get('version')}"
            OutboxEvent.objects.create(
                business_key=business_key,
                event_type=event_type,
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=payload,
                payload_hash=canonical_json_hash(payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )
        except Exception as e:
            logger.warning(f"Could not emit outbox event for {event_type}: {e}")
