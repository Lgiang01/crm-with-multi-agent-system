"""
Agent Runtime Top-Level URLs.
Re-exports url patterns from agent_runtime.api.urls.
"""

from agent_runtime.api.urls import app_name, urlpatterns

__all__ = ['app_name', 'urlpatterns']
