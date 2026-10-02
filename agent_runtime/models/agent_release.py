import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _


class AgentRelease(models.Model):
    """
    Immutable release snapshot of AI system configuration, prompts, models, and policy rules.
    Enforces reproducible and auditable execution.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Release ID')
    )
    name = models.CharField(
        max_length=100,
        verbose_name=_('Release Name')
    )
    version = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        verbose_name=_('Version'),
        help_text=_('Unique semantic version tag, e.g. v1.0.0 or 2026.10.02-alpha.')
    )
    is_active = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_('Is Active'),
        help_text=_('Whether this release is the current active target for new runs.')
    )
    prompt_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Prompt Hash'),
        help_text=_('SHA-256 hash of system prompts and template bundles.')
    )
    provider_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Provider Hash'),
        help_text=_('SHA-256 hash of LLM model and provider configurations.')
    )
    tool_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Tool Hash'),
        help_text=_('SHA-256 hash of tool schema definitions.')
    )
    policy_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Policy Hash'),
        help_text=_('SHA-256 hash of deterministic policy rules.')
    )
    allowed_capabilities = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Allowed Capabilities'),
        help_text=_('List of enabled capability strings, e.g. ["knowledge", "operations", "sales"].')
    )
    egress_allowlist = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Egress Allowlist'),
        help_text=_('List of permitted external egress domains and endpoints.')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created At')
    )
    activated_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Activated At')
    )

    class Meta:
        verbose_name = _('Agent Release')
        verbose_name_plural = _('Agent Releases')
        ordering = ['-created_at']

    def __str__(self):
        return f"AgentRelease {self.name} v{self.version} (active={self.is_active})"
