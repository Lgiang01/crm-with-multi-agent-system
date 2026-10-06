"""
Transactional Outbox signals for knowledge source invalidation (Phase 07 WP4).
Emits 'knowledge.source_invalidated' events when help.Paragraph or crm.Product
records are created, updated, deleted, or when Paragraph group visibility is altered.
Committed atomically within the same database transaction as domain mutations.
"""

import logging
from django.db.models.signals import post_save, post_delete, m2m_changed
from django.dispatch import receiver
from django.utils import timezone

from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.models.enums import OutboxStatus
from agent_runtime.ledger.idempotency import canonical_json_hash
from help.models import Paragraph
from crm.models import Product

logger = logging.getLogger(__name__)


def create_invalidation_outbox_event(
    source_model: str,
    source_id: str,
    change_type: str,
) -> OutboxEvent:
    """
    Atomically creates an OutboxEvent for knowledge source invalidation.
    Payload strictly matches WP4 specification.
    """
    timestamp = timezone.now().isoformat()
    payload = {
        'source_model': source_model,
        'source_id': str(source_id),
        'change_type': change_type,
        'timestamp': timestamp,
    }
    business_key = f"{source_model}:{source_id}"

    event = OutboxEvent.objects.create(
        business_key=business_key,
        event_type='knowledge.source_invalidated',
        schema_version='1.0.0',
        producer='django_control_plane',
        payload=payload,
        payload_hash=canonical_json_hash(payload),
        redaction_class='STRICT_PII',
        status=OutboxStatus.PENDING,
    )
    logger.debug(
        "Created knowledge invalidation OutboxEvent %s for %s (%s)",
        event.event_id,
        business_key,
        change_type,
    )
    return event


@receiver(post_save, sender=Paragraph)
@receiver(post_save, sender=Product)
def handle_source_model_post_save(sender, instance, created, raw=False, **kwargs):
    """Fires CREATE or UPDATE invalidation OutboxEvent upon Paragraph or Product save."""
    if raw:
        return

    source_model = 'help.paragraph' if sender is Paragraph or isinstance(instance, Paragraph) else 'crm.product'
    change_type = 'CREATE' if created else 'UPDATE'
    create_invalidation_outbox_event(
        source_model=source_model,
        source_id=str(instance.id),
        change_type=change_type,
    )


@receiver(post_delete, sender=Paragraph)
@receiver(post_delete, sender=Product)
def handle_source_model_post_delete(sender, instance, **kwargs):
    """Fires DELETE invalidation OutboxEvent upon Paragraph or Product deletion."""
    source_model = 'help.paragraph' if sender is Paragraph or isinstance(instance, Paragraph) else 'crm.product'
    create_invalidation_outbox_event(
        source_model=source_model,
        source_id=str(instance.id),
        change_type='DELETE',
    )


@receiver(m2m_changed, sender=Paragraph.groups.through)
def handle_paragraph_groups_m2m_changed(sender, instance, action, reverse, model, pk_set, **kwargs):
    """
    Fires invalidation OutboxEvent when Paragraph group visibility (ACL) is modified.
    REVOKE_ACL is emitted on post_remove and post_clear; UPDATE on post_add.
    """
    if action not in ('post_add', 'post_remove', 'post_clear'):
        return

    change_type = 'REVOKE_ACL' if action in ('post_remove', 'post_clear') else 'UPDATE'

    if not reverse:
        create_invalidation_outbox_event(
            source_model='help.paragraph',
            source_id=str(instance.id),
            change_type=change_type,
        )
    else:
        # reverse=True: instance is Group, pk_set contains Paragraph IDs
        if pk_set:
            for p_id in pk_set:
                create_invalidation_outbox_event(
                    source_model='help.paragraph',
                    source_id=str(p_id),
                    change_type=change_type,
                )
