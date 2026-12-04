from flask import jsonify


def success_response(message="Success", data=None, status_code=200, meta=None):
    payload = {
        "success": True,
        "message": message,
        "data": data if data is not None else {},
    }
    if meta is not None:
        payload["meta"] = meta
    return jsonify(payload), status_code


def error_response(message="An error occurred", errors=None, status_code=400):
    payload = {
        "success": False,
        "message": message,
        "errors": errors if errors is not None else {},
    }
    return jsonify(payload), status_code
