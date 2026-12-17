from uuid import uuid4

from rest_framework.views import exception_handler


def api_exception(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    detail = data.get("detail") if isinstance(data, dict) else None
    response.data = {"error": {
        "code": getattr(detail, "code", "validation_error"),
        "message": str(detail or "Check the highlighted fields."),
        "fields": {} if detail else data,
        "request_id": uuid4().hex,
    }}
    return response
