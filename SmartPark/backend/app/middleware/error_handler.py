from werkzeug.exceptions import HTTPException
from app.utils.responses import error_response


def register_error_handlers(app):
    @app.errorhandler(400)
    def handle_400(err):
        return error_response("Bad request", errors={"detail": str(err)}, status_code=400)

    @app.errorhandler(401)
    def handle_401(err):
        return error_response("Authentication required", status_code=401)

    @app.errorhandler(403)
    def handle_403(err):
        return error_response("Access forbidden", status_code=403)

    @app.errorhandler(404)
    def handle_404(err):
        return error_response("Resource not found", status_code=404)

    @app.errorhandler(405)
    def handle_405(err):
        return error_response("Method not allowed", status_code=405)

    @app.errorhandler(429)
    def handle_429(err):
        return error_response("Rate limit exceeded", status_code=429)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        return error_response(err.description or "HTTP error", status_code=err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        app.logger.exception("Unhandled server exception: %s", type(err).__name__)
        return error_response("An internal server error occurred.", status_code=500)
