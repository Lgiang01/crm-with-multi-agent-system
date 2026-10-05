import json
from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe


class ReadOnlyControlPlaneAdmin(admin.ModelAdmin):
    """
    Base Admin Class for Phase 03 Control Plane Cockpit.
    INVAR-06 / NON-NEGOTIABLE RULE 6:
    The Phase 03 Cockpit is strictly READ-ONLY.
    Zero Approve/Reject buttons. Zero Add/Change/Delete mutations.
    Interactive approval buttons are deferred to Phase 05.
    """
    actions = None
    list_per_page = 25

    @staticmethod
    def _resolve_actor(user):
        if not getattr(user, 'is_authenticated', False):
            return None
        from agent_runtime.policy.actor_context import ActorContext
        return ActorContext.from_user(user)

    @classmethod
    def _has_governance_access(cls, user) -> bool:
        actor = cls._resolve_actor(user)
        if not actor:
            return False
        return bool(
            actor.is_superuser
            or actor.is_superoperator
            or actor.is_chief
            or actor.is_manager
            or actor.is_operator
        )

    def has_module_permission(self, request):
        if self._has_governance_access(request.user):
            return True
        return super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        if not self._has_governance_access(request.user) and not super().has_view_permission(request, obj=obj):
            return False
        if obj is not None:
            actor = self._resolve_actor(request.user)
            if actor and not (actor.is_superuser or actor.is_superoperator):
                obj_dept_id = None
                if hasattr(obj, 'department_id') and obj.department_id is not None:
                    obj_dept_id = obj.department_id
                elif hasattr(obj, 'run') and getattr(obj, 'run', None) is not None:
                    obj_dept_id = getattr(obj.run, 'department_id', None)
                if obj_dept_id is not None and actor.department_id != obj_dept_id:
                    return False
        return True

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        actor = self._resolve_actor(request.user)
        if not actor or actor.is_superuser or actor.is_superoperator:
            return qs
        field_names = {f.name for f in self.model._meta.fields}
        if 'department' in field_names:
            if actor.department_id is None:
                return qs.none()
            return qs.filter(department_id=actor.department_id)
        if 'run' in field_names:
            if actor.department_id is None:
                return qs.none()
            return qs.filter(run__department_id=actor.department_id)
        return qs

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        # Automatically make all model fields readonly in detail view
        fields = [f.name for f in self.model._meta.fields]
        return fields

    def render_json_preview(self, json_data, max_length=200):
        """Format JSON data safely with indentation."""
        if not json_data:
            return mark_safe('<span style="color: #888;">—</span>')
        try:
            dumped = json.dumps(json_data, indent=2, ensure_ascii=False)
            if len(dumped) > max_length:
                dumped = dumped[:max_length] + '\n... (truncated)'
            return format_html('<pre style="margin: 0; font-size: 11px; max-height: 150px; overflow-y: auto;">{}</pre>', dumped)
        except Exception:
            return str(json_data)

    def render_badge(self, text, color='#4B5563', bg_color='#F3F4F6'):
        """Render a clean, muted badge following Warm Monochrome design principles."""
        return format_html(
            '<span style="display: inline-block; padding: 2px 8px; border-radius: 4px; '
            'font-size: 11px; font-weight: 600; color: {}; background-color: {}; '
            'border: 1px solid rgba(0,0,0,0.06);">{}</span>',
            color, bg_color, text
        )
