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
