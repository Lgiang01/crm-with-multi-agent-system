"""
Diff computation service for proposed agent mutations vs target ORM instances.
Computes field-level granular diffs and respects field-level redaction rules.
"""

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.db import models

from agent_runtime.models import ActionProposal
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.redaction import (
    DEFAULT_DEPARTMENT_RESTRICTED_FIELDS,
    DEFAULT_SENSITIVE_FIELDS,
    REDACTED_LABEL,
    RedactionService,
)


@dataclass
class DiffField:
    """Represents the diff comparison of a single field."""
    field_name: str
    current_value: Any
    proposed_value: Any
    is_changed: bool
    is_sensitive: bool = False
    is_redacted: bool = False

    @property
    def change_type(self) -> str:
        """Human-readable change classification for Governance Cockpit UI."""
        if self.is_redacted:
            return "REDACTED"
        if not self.is_changed:
            return "UNCHANGED"
        if self.current_value is None:
            return "ADDED"
        if self.proposed_value is None:
            return "REMOVED"
        return "MODIFIED"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)



@dataclass
class ProposalDiff:
    """Collection of DiffFields comparing proposed changes with existing database state."""
    is_new_record: bool
    target_type: str
    target_id: Optional[str]
    fields: List[DiffField] = field(default_factory=list)
    has_changes: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_new_record": self.is_new_record,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "fields": [f.to_dict() for f in self.fields],
            "has_changes": self.has_changes,
        }


class DiffService:
    """
    Service comparing proposed mutation payload against current database state.
    """

    @classmethod
    def compute_diff(
        cls,
        target_content_type: Any,
        target_id: Optional[Any],
        proposed_changes: Dict[str, Any],
        actor: Optional[ActorContext] = None,
        target_department_id: Optional[int] = None,
        before_snapshot: Optional[Dict[str, Any]] = None,
    ) -> ProposalDiff:
        """
        Compare proposed changes field-by-field against target ORM instance
        (or historical before_snapshot if the proposal has already been executed).
        If target does not exist or target_id is empty, marks is_new_record=True.
        """
        model_class, type_str = cls._resolve_model_class(target_content_type)
        instance = None

        if model_class is not None and target_id not in (None, ""):
            try:
                instance = model_class.objects.filter(pk=target_id).first()
            except Exception:
                instance = None

        is_new_record = (instance is None and before_snapshot is None)
        diff_fields: List[DiffField] = []

        is_admin = bool(actor and actor.is_superuser)
        is_same_dept_chief = bool(
            actor
            and actor.is_chief
            and actor.department_id is not None
            and target_department_id is not None
            and actor.department_id == target_department_id
        )

        for field_name, proposed_val in proposed_changes.items():
            k_lower = str(field_name).lower()
            is_sensitive = k_lower in DEFAULT_SENSITIVE_FIELDS
            is_dept_restricted = k_lower in DEFAULT_DEPARTMENT_RESTRICTED_FIELDS

            # Check ACL visibility
            should_redact = False
            if is_sensitive and not is_admin:
                should_redact = True
            elif is_dept_restricted and not (is_admin or is_same_dept_chief):
                should_redact = True

            if is_new_record:
                curr_val = None
                is_changed = True
            elif before_snapshot is not None and field_name in before_snapshot:
                curr_val = before_snapshot.get(field_name)
                is_changed = cls._values_differ(curr_val, proposed_val)
            else:
                curr_val = cls._extract_field_value(instance, field_name)
                is_changed = cls._values_differ(curr_val, proposed_val)

            # Apply redaction
            display_curr = curr_val
            display_prop = proposed_val

            if should_redact:
                display_curr = REDACTED_LABEL if curr_val is not None else None
                display_prop = REDACTED_LABEL
            elif not is_admin:
                # Mask PII in strings
                if isinstance(display_curr, str):
                    display_curr = RedactionService.redact_text(display_curr)
                if isinstance(display_prop, str):
                    display_prop = RedactionService.redact_text(display_prop)

            diff_fields.append(
                DiffField(
                    field_name=field_name,
                    current_value=display_curr,
                    proposed_value=display_prop,
                    is_changed=is_changed,
                    is_sensitive=is_sensitive,
                    is_redacted=should_redact,
                )
            )

        has_changes = any(df.is_changed for df in diff_fields)

        return ProposalDiff(
            is_new_record=is_new_record,
            target_type=type_str,
            target_id=str(target_id) if target_id is not None else None,
            fields=diff_fields,
            has_changes=has_changes,
        )

    @classmethod
    def compute_proposal_diff(
        cls,
        proposal: ActionProposal,
        actor: Optional[ActorContext] = None,
    ) -> ProposalDiff:
        """
        Compute diff for a given ActionProposal instance.
        """
        target_ct = proposal.target_content_type
        target_id = proposal.target_object_id

        # Determine target department
        target_dept_id = None
        if proposal.run and proposal.run.department_id:
            target_dept_id = proposal.run.department_id
        elif proposal.target and hasattr(proposal.target, 'department_id'):
            target_dept_id = proposal.target.department_id

        # Extract changes payload from sanitized_input
        payload = proposal.sanitized_input
        if isinstance(payload, dict):
            # Check if wrapped in changes/fields or direct dict
            if "changes" in payload and isinstance(payload["changes"], dict):
                changes = payload["changes"]
            elif "fields" in payload and isinstance(payload["fields"], dict):
                changes = payload["fields"]
            else:
                changes = payload
        else:
            changes = {}

        before_snapshot: Optional[Dict[str, Any]] = None
        if proposal.status == "EXECUTED":
            try:
                inv = getattr(proposal, "tool_invocation", None)
                if inv and inv.outbox_event and isinstance(inv.outbox_event.payload, dict):
                    snap = inv.outbox_event.payload.get("before_snapshot")
                    if isinstance(snap, dict):
                        before_snapshot = snap
            except (AttributeError, LookupError, TypeError):
                before_snapshot = None

        return cls.compute_diff(
            target_content_type=target_ct,
            target_id=target_id,
            proposed_changes=changes,
            actor=actor,
            target_department_id=target_dept_id,
            before_snapshot=before_snapshot,
        )

    @classmethod
    def _resolve_model_class(cls, target_content_type: Any) -> tuple[Optional[type], str]:
        """Resolves target_content_type to a Django model class and human-readable name."""
        if target_content_type is None:
            return None, "Unknown"

        if isinstance(target_content_type, ContentType):
            model_cls = target_content_type.model_class()
            return model_cls, f"{target_content_type.app_label}.{target_content_type.model}"

        if isinstance(target_content_type, type) and issubclass(target_content_type, models.Model):
            return target_content_type, f"{target_content_type._meta.app_label}.{target_content_type._meta.model_name}"

        if isinstance(target_content_type, str):
            if "." in target_content_type:
                app_label, model_name = target_content_type.split(".", 1)
                try:
                    model_cls = apps.get_model(app_label, model_name)
                    return model_cls, target_content_type
                except LookupError:
                    return None, target_content_type
            else:
                try:
                    model_cls = apps.get_model("crm", target_content_type)
                    return model_cls, f"crm.{target_content_type}"
                except LookupError:
                    return None, target_content_type

        return None, str(target_content_type)

    @classmethod
    def _extract_field_value(cls, instance: Any, field_name: str) -> Any:
        """Extract current value of field from model instance."""
        if hasattr(instance, field_name):
            val = getattr(instance, field_name)
            if callable(val) and not isinstance(val, models.Manager):
                try:
                    val = val()
                except Exception:
                    pass
            if isinstance(val, models.Model):
                return getattr(val, "pk", str(val))
            return val

        if hasattr(instance, f"{field_name}_id"):
            return getattr(instance, f"{field_name}_id")

        return None

    @classmethod
    def _values_differ(cls, val1: Any, val2: Any) -> bool:
        """Determine if two field values represent a functional difference."""
        if val1 == val2:
            return False

        if val1 is None and val2 == "":
            return False
        if val2 is None and val1 == "":
            return False

        # Numeric conversions
        if isinstance(val1, int) and isinstance(val2, str):
            try:
                return val1 != int(val2)
            except ValueError:
                return True
        if isinstance(val2, int) and isinstance(val1, str):
            try:
                return int(val1) != val2
            except ValueError:
                return True

        # Date / Datetime isoformat comparison
        if isinstance(val1, (date, datetime)) and isinstance(val2, str):
            return val1.isoformat() != val2
        if isinstance(val2, (date, datetime)) and isinstance(val1, str):
            return val2.isoformat() != val1

        # UUID string comparison
        if isinstance(val1, UUID) and isinstance(val2, str):
            return str(val1) != val2
        if isinstance(val2, UUID) and isinstance(val1, str):
            return str(val2) != val1

        return str(val1) != str(val2)
