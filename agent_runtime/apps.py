from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class AgentRuntimeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'agent_runtime'
    verbose_name = _('Agent Runtime')
