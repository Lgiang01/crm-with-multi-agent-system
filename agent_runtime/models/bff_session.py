import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class BFFSessionBinding(models.Model):
    """
    Control Plane model binding a short-lived BFF server-side token to a Django session.
    Maintains server-side authority (INVAR-01) with cryptographic anti-replay and
    instant audience revocation capability.
    Raw tokens are NEVER stored; only SHA-256 token_hash is persisted.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Binding ID')
    )
    token_hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        verbose_name=_('Token Hash (SHA-256)'),
        help_text=_('SHA-256 hash of server-only token. Raw token is never stored.')
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bff_sessions',
        verbose_name=_('Actor'),
        help_text=_('Authenticated user for whom this BFF session was bound.')
    )
    issuer = models.CharField(
        max_length=128,
        default='crm-django-control-plane',
        verbose_name=_('Issuer')
    )
    audience = models.CharField(
        max_length=128,
        default='crm-workspace-bff',
        verbose_name=_('Audience')
    )
    authorized_party = models.CharField(
        max_length=128,
        default='nextjs-workspace-server',
        verbose_name=_('Authorized Party')
    )
    session_version = models.CharField(
        max_length=64,
        verbose_name=_('Session Version'),
        help_text=_('Cryptographic hash of Django session key and actor auth signature.')
    )
    nonce = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        verbose_name=_('Anti-Replay Nonce')
    )
    revocation_generation = models.IntegerField(
        default=1,
        verbose_name=_('Revocation Generation')
    )
    expires_at = models.DateTimeField(
        db_index=True,
        verbose_name=_('Expires At')
    )
    is_revoked = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_('Is Revoked')
    )
    revoked_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Revoked At')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created At')
    )

    class Meta:
        verbose_name = _('BFF Session Binding')
        verbose_name_plural = _('BFF Session Bindings')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['actor', 'expires_at', 'is_revoked'], name='bff_actor_exp_rev_idx'),
            models.Index(fields=['audience', 'revocation_generation', 'is_revoked'], name='bff_aud_gen_rev_idx'),
        ]

    def __str__(self):
        return f"BFFSessionBinding({self.id}, actor={self.actor_id}, aud={self.audience})"

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    @property
    def is_active(self) -> bool:
        return not self.is_revoked and not self.is_expired

    def revoke(self):
        self.is_revoked = True
        self.revoked_at = timezone.now()
        self.save(update_fields=['is_revoked', 'revoked_at'])
