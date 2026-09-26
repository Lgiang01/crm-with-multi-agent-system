import hashlib
import json
import os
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
    default_log = settings.BASE_DIR / 'media' / 'migration_evidence' / 'fence_ingress.log'
    log_file = Path(getattr(settings, 'FENCE_INGRESS_LOG', default_log))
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
            f.flush()
            os.fsync(f.fileno())
    except Exception as e:
        print(f"[FENCE_AUDIT_ERROR] Failed to write fence log: {e}")


def spool_ingress_payload(source: str, payload, headers=None, client_ip=None, signature=None) -> str:
    """
    Save authenticated in-flight ingress payload to a durable disk spool queue with fsync.
    Guarantees zero-loss for asynchronous external provider webhooks.
    """
    spool_dir = Path(getattr(settings, 'INGRESS_SPOOL_DIR', settings.BASE_DIR / 'media' / 'ingress_spool'))
    spool_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(spool_dir, 0o700)
    except Exception:
        pass

    # Safety limits: max 5000 spool files, max 2MB payload
    existing_files = list(spool_dir.glob("*.json"))
    if len(existing_files) >= 5000:
        raise ValueError("Spool queue limit reached (max 5000 unhandled events)")

    payload_bytes = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    if len(payload_bytes) > 2 * 1024 * 1024:
        raise ValueError("Payload size exceeds 2MB limit")

    raw_key = f"{source}:{payload.get('event')}:{payload.get('call_start')}:{signature}:{client_ip}"
    idempotency_key = hashlib.sha256(raw_key.encode('utf-8')).hexdigest()

    file_id = f"{source}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.json"
    file_path = spool_dir / file_id

    data = {
        "id": file_id,
        "source": source,
        "idempotency_key": idempotency_key,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "client_ip": client_ip,
        "signature": signature,
        "headers": dict(headers) if headers else {},
        "payload": payload,
        "replayed": False,
    }

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())

    try:
        os.chmod(file_path, 0o600)
    except Exception:
        pass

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
    - VoIP mutations are verified (IP + HMAC) before spooling durably to disk.
    - Unauthenticated VoIP webhooks are rejected with 403.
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

        # Mutating requests: handle VoIP by authenticating before spooling
        if '/voip' in request.path:
            event = request.POST.get('event')
            if event == 'NOTIFY_RECORD':
                return HttpResponse('')

            from voip.views.voipwebhook import extract_voip_data_string, is_authenticated
            data = extract_voip_data_string(request.POST)

            if not is_authenticated(request, data):
                audit_fence_rejection('voip_unauthenticated_blocked', request=request, details={'event': event})
                return HttpResponse('Forbidden', status=403)

            spool_ingress_payload(
                'voip',
                request.POST.dict(),
                headers=dict(request.headers),
                client_ip=request.META.get('REMOTE_ADDR'),
                signature=request.headers.get('Signature')
            )
            audit_fence_rejection('voip_webhook_spooled', request=request, details={'event': event})
            return HttpResponse('OK', status=200)

        # All other mutating requests (Admin POST, form POST, etc.) are rejected with 503
        return fence_maintenance_response(request, source="fenced_mutation_ingress")

