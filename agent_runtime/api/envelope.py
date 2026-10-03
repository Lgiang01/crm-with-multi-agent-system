import json
from typing import Any, Dict, Optional
from django.http import JsonResponse


def api_success(
    data: Any = None,
    meta: Optional[Dict[str, Any]] = None,
    status_code: int = 200
) -> JsonResponse:
    """
    Standard successful API response envelope.
    {
        "success": true,
        "data": ...,
        "error": null,
        "meta": {...}
    }
    """
    response_payload = {
        "success": True,
        "data": data,
        "error": None,
        "meta": meta or {}
    }
    return JsonResponse(response_payload, status=status_code, safe=False)


def api_error(
    code: str,
    message: str,
    details: Optional[Any] = None,
    meta: Optional[Dict[str, Any]] = None,
    status_code: int = 400
) -> JsonResponse:
    """
    Standard error API response envelope.
    {
        "success": false,
        "data": null,
        "error": {
            "code": code,
            "message": message,
            "details": details
        },
        "meta": {...}
    }
    """
    response_payload = {
        "success": False,
        "data": None,
        "error": {
            "code": code,
            "message": message,
            "details": details
        },
        "meta": meta or {}
    }
    return JsonResponse(response_payload, status=status_code, safe=False)
