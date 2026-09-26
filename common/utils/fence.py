import os
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.http import HttpResponse, JsonResponse


def is_migration_fence_active() -> bool:
    """Check if the migration fence is active from environment/settings."""
    return getattr(settings, 'MIGRATION_FENCE_ENABLED', False)


def audit_fence_rejection(source: str, request=None, details=None) -> None:
    """
    Log fence rejection to a dedicated external log file on disk.
    NEVER write to the CRM database while the fence is active.
    """
    log_file = Path(getattr(settings, 'FENCE_INGRESS_LOG', settings.BASE_DIR / 'fence_ingress.log'))
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "details": details or {},
    }
    if request:
        entry["method"] = request.method
        entry["path"] = request.path
        entry["client_ip"] = request.META.get('REMOTE_ADDR')

    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    except Exception as e:
        # Failsafe fallback: stderr print
        print(f"[FENCE_AUDIT_ERROR] Failed to write fence log: {e}")


def spool_ingress_payload(source: str, payload, headers=None) -> str:
    """
    Save in-flight ingress payload to a durable disk spool queue.
    Guarantees zero-loss for asynchronous external provider webhooks.
    """
    spool_dir = Path(getattr(settings, 'INGRESS_SPOOL_DIR', settings.BASE_DIR / 'media' / 'ingress_spool'))
    spool_dir.mkdir(parents=True, exist_ok=True)
    
    file_id = f"{source}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.json"
    file_path = spool_dir / file_id
    
    data = {
        "id": file_id,
        "source": source,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "headers": dict(headers) if headers else {},
        "payload": payload,
        "replayed": False,
    }
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        
    return str(file_path)


def fence_maintenance_response(request, source: str = "web_ingress"):
    """
    Generate an audited HTTP 503 Service Unavailable maintenance response.
    Includes Retry-After: 300 header.
    """
    audit_fence_rejection(source, request=request)
    
    retry_seconds = "300"
    message = "CRM system is undergoing maintenance. Please retry in a few minutes."
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('accept', ''):
        response = JsonResponse({"error": "service_unavailable", "message": message, "retry_after": 300}, status=503)
    else:
        response = HttpResponse(
            f"<html><body><h1>503 Service Unavailable</h1><p>{message}</p></body></html>",
            status=503,
            content_type="text/html"
        )
    response['Retry-After'] = retry_seconds
    return response


class MigrationFenceMiddleware:
    """
    Global middleware enforcing the migration fence when MIGRATION_FENCE_ENABLED=True.
    - All mutating requests (POST, PUT, PATCH, DELETE) are fenced.
    - VoIP mutations are spooled durably to disk.
    - Admin mutations are blocked with an audited 503 response.
    - Public forms are blocked even on GET.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not is_migration_fence_active():
            return self.get_response(request)

        # Allow operational health checks if any
        if request.path in ('/health/', '/ready/'):
            return self.get_response(request)

        # Handle safe read-only methods
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            if '/add_request' in request.path or '/contact_form' in request.path:
                return fence_maintenance_response(request, source="public_form_view")
            return self.get_response(request)

        # Mutating requests: handle VoIP by spooling
        if '/voip' in request.path:
            spool_ingress_payload('voip', request.POST.dict(), headers=dict(request.headers))
            audit_fence_rejection('voip_webhook_middleware', request=request, details={'event': request.POST.get('event')})
            return HttpResponse('OK', status=200)

        # All other mutating requests (Admin POST, form POST, etc.) are rejected with 503
        return fence_maintenance_response(request, source="fenced_mutation_ingress")

