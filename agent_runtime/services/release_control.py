"""
Release Control Service for Agent Runtime Governance (WP5).
Provides atomic Compare-And-Swap (CAS) updates on AgentRelease and KnowledgeActivePointer.

Operations:
1. activate_release(release_id, expected_version, actor):
   - Optimistic lock check against expected_version
   - Atomic swap (set target is_active=True, deactivates all other releases)
   - Transactional Outbox audit log
2. revoke_release(release_id, expected_version, actor):
   - Optimistic lock check against expected_version
   - Cannot revoke if it is the sole active release
   - Sets is_active=False
   - Transactional Outbox audit log
3. update_knowledge_pointer(scope, slot, version_token, target_run_id=None, actor=None):
   - Blue/Green slot swap (BLUE / GREEN)
   - CAS on version_token
   - Sub-second rollback capability
   - Transactional Outbox audit log

Permissions:
- Restricted to Superoperator (is_superoperator) or Superuser (is_superuser).
"""
import logging
import uuid
from typing import Any, Dict, Optional
from django.db import connection, transaction
from django.utils import timezone

from agent_runtime.ledger.idempotency import canonical_json_hash
from agent_runtime.models.agent_release import AgentRelease
from agent_runtime.models.enums import IndexRunStatus, OutboxStatus
from agent_runtime.models.knowledge_index import (
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.policy.actor_context import ActorContext

logger = logging.getLogger(__name__)


class ReleaseControlError(Exception):
    """Base exception for release control errors."""
    pass


class ReleaseNotFoundError(ReleaseControlError, LookupError):
    """Raised when an AgentRelease is not found."""
    pass


class StaleVersionError(ReleaseControlError, ValueError):
    """Raised when expected_version does not match current version (optimistic lock failure)."""
    pass


class CannotRevokeOnlyActiveReleaseError(ReleaseControlError, ValueError):
    """Raised when attempting to revoke the only active release in the system."""
    pass


class ReleasePermissionError(ReleaseControlError, PermissionError):
    """Raised when actor does not have Superoperator or Superuser authority."""
    def __init__(self, message: str, reason_code: str = 'PERMISSION_DENIED'):
        super().__init__(message)
        self.reason_code = reason_code


class VersionTokenMismatchError(ReleaseControlError, ValueError):
    """Raised when version_token CAS mismatch occurs on KnowledgeActivePointer."""
    pass


class KnowledgePointerNotFoundError(ReleaseControlError, LookupError):
    """Raised when KnowledgeActivePointer for scope is not found."""
    pass


class KnowledgeRunNotFoundError(ReleaseControlError, LookupError):
    """Raised when KnowledgeIndexRun for slot cannot be found."""
    pass


def _check_superoperator_permission(actor: Any) -> ActorContext:
    """Enforce that actor is authenticated and has superoperator or superuser role."""
    if actor is None:
        raise ReleasePermissionError(
            "Actor is required for release control operations.",
            reason_code="UNAUTHENTICATED_ACTOR"
        )
    if isinstance(actor, ActorContext):
        actor_ctx = actor
    elif hasattr(actor, 'is_authenticated'):
        if not actor.is_authenticated:
            raise ReleasePermissionError(
                "Actor must be authenticated.",
                reason_code="UNAUTHENTICATED_ACTOR"
            )
        actor_ctx = ActorContext.from_user(actor)
    else:
        raise ReleasePermissionError(
            f"Cannot resolve ActorContext from actor of type {type(actor)}.",
            reason_code="INVALID_ACTOR"
        )

    if not (actor_ctx.is_superoperator or actor_ctx.is_superuser):
        raise ReleasePermissionError(
            "Only Superoperators and Superusers are authorized for release control operations.",
            reason_code="NOT_SUPEROPERATOR"
        )
    return actor_ctx


class ReleaseControlService:
    """Service providing CAS lifecycle management for AI Releases and Knowledge Pointers."""

    @classmethod
    def activate_release(
        cls,
        release_id: Any,
        expected_version: str,
        actor: Any,
    ) -> Dict[str, Any]:
        """
        Atomically activates an AgentRelease matching expected_version (CAS)
        and deactivates all other active releases.
        """
        actor_ctx = _check_superoperator_permission(actor)

        with transaction.atomic():
            if connection.vendor == 'postgresql':
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_xact_lock(hashtext('agent_release_activate'));")
            try:
                release = AgentRelease.objects.select_for_update().get(id=release_id)
            except AgentRelease.DoesNotExist:
                raise ReleaseNotFoundError(f"AgentRelease {release_id} does not exist.")

            # Verify expected_version match (optimistic locking)
            if release.version != expected_version:
                raise StaleVersionError(
                    f"Expected release version '{expected_version}', but found '{release.version}'."
                )

            # Atomic swap: Deactivate any other active releases
            AgentRelease.objects.filter(is_active=True).exclude(
                id=release.id
            ).update(is_active=False)

            # Activate target release
            now = timezone.now()
            release.is_active = True
            release.activated_at = now
            release.save(update_fields=['is_active', 'activated_at'])

            # Audit log via OutboxEvent
            outbox_payload = {
                "release_id": str(release.id),
                "name": release.name,
                "version": release.version,
                "activated_by": actor_ctx.username,
                "activated_at": now.isoformat(),
            }
            outbox_event = OutboxEvent.objects.create(
                business_key=f"release:{release.id}:activate",
                event_type="governance.release_activated",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

            return {
                'success': True,
                'release_id': str(release.id),
                'name': release.name,
                'version': release.version,
                'is_active': release.is_active,
                'activated_at': release.activated_at,
                'activated_by': actor_ctx.username,
                'outbox_event_id': str(outbox_event.event_id),
            }

    @classmethod
    def revoke_release(
        cls,
        release_id: Any,
        expected_version: str,
        actor: Any,
    ) -> Dict[str, Any]:
        """
        Revokes an AgentRelease by setting is_active=False.
        Cannot revoke if it is the only active release in the system.
        """
        actor_ctx = _check_superoperator_permission(actor)

        with transaction.atomic():
            if connection.vendor == 'postgresql':
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_xact_lock(hashtext('agent_release_activate'));")
            try:
                release = AgentRelease.objects.select_for_update().get(id=release_id)
            except AgentRelease.DoesNotExist:
                raise ReleaseNotFoundError(f"AgentRelease {release_id} does not exist.")

            if release.version != expected_version:
                raise StaleVersionError(
                    f"Expected release version '{expected_version}', but found '{release.version}'."
                )

            if release.is_active:
                active_count = (
                    AgentRelease.objects.select_for_update()
                    .filter(is_active=True)
                    .count()
                )
                if active_count <= 1:
                    raise CannotRevokeOnlyActiveReleaseError(
                        f"Cannot revoke release {release.id} (v{release.version}): "
                        "it is the only active release in the system."
                    )

            release.is_active = False
            release.save(update_fields=['is_active'])

            outbox_payload = {
                "release_id": str(release.id),
                "name": release.name,
                "version": release.version,
                "revoked_by": actor_ctx.username,
            }
            outbox_event = OutboxEvent.objects.create(
                business_key=f"release:{release.id}:revoke",
                event_type="governance.release_revoked",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

            return {
                'success': True,
                'release_id': str(release.id),
                'name': release.name,
                'version': release.version,
                'is_active': release.is_active,
                'revoked_by': actor_ctx.username,
                'outbox_event_id': str(outbox_event.event_id),
            }

    @classmethod
    def update_knowledge_pointer(
        cls,
        scope: str,
        slot: str,
        version_token: str,
        target_run_id: Optional[Any] = None,
        actor: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Performs Blue/Green slot swap with CAS check on version_token for KnowledgeActivePointer.
        Provides sub-second rollback capability.
        """
        actor_ctx = _check_superoperator_permission(actor)

        with transaction.atomic():
            pointer = (
                KnowledgeActivePointer.objects.select_for_update()
                .filter(scope=scope)
                .first()
            )
            if pointer is None:
                raise KnowledgePointerNotFoundError(
                    f"KnowledgeActivePointer with scope '{scope}' not found."
                )

            # CAS verification on version_token
            if str(pointer.version_token) != str(version_token):
                raise VersionTokenMismatchError(
                    f"CAS version token mismatch for scope '{scope}'. "
                    f"Expected '{version_token}', found '{pointer.version_token}'."
                )

            # Resolve target KnowledgeIndexRun
            if target_run_id is not None:
                try:
                    target_run = (
                        KnowledgeIndexRun.objects.select_for_update()
                        .get(id=target_run_id)
                    )
                except KnowledgeIndexRun.DoesNotExist:
                    raise KnowledgeRunNotFoundError(
                        f"KnowledgeIndexRun {target_run_id} does not exist."
                    )
                if target_run.slot != slot:
                    raise ValueError(
                        f"Target run slot '{target_run.slot}' does not match requested slot '{slot}'."
                    )
            else:
                target_run = (
                    KnowledgeIndexRun.objects.select_for_update()
                    .filter(slot=slot)
                    .order_by('-created_at')
                    .first()
                )
                if target_run is None:
                    raise KnowledgeRunNotFoundError(
                        f"No KnowledgeIndexRun found for slot '{slot}'."
                    )

            previous_run_id = pointer.active_run_id
            new_version_token = uuid.uuid4().hex

            pointer.active_run = target_run
            pointer.version_token = new_version_token
            pointer.version += 1
            pointer.save(update_fields=['active_run', 'version_token', 'version', 'updated_at'])

            target_run.status = IndexRunStatus.ACTIVE
            target_run.save(update_fields=['status'])

            outbox_payload = {
                "scope": scope,
                "slot": slot,
                "previous_run_id": str(previous_run_id) if previous_run_id else None,
                "active_run_id": str(target_run.id),
                "version": pointer.version,
                "new_version_token": new_version_token,
                "updated_by": actor_ctx.username,
            }
            outbox_event = OutboxEvent.objects.create(
                business_key=f"knowledge_pointer:{scope}:{pointer.version}",
                event_type="governance.knowledge_pointer_updated",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

            return {
                'success': True,
                'scope': scope,
                'slot': slot,
                'previous_run_id': str(previous_run_id) if previous_run_id else None,
                'active_run_id': str(target_run.id),
                'version': pointer.version,
                'version_token': new_version_token,
                'updated_by': actor_ctx.username,
                'outbox_event_id': str(outbox_event.event_id),
            }
