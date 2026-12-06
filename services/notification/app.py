from flask import Flask, jsonify
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config import PORT


app = Flask(__name__)
app.json.sort_keys = False


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


@app.errorhandler(HTTPException)
def handle_http_error(exc):
    if exc.code == 404:
        return error_response(404, "NOT_FOUND", f"No endpoint at {exc.description}")
    if exc.code == 405:
        return error_response(405, "METHOD_NOT_ALLOWED", exc.description)
    return error_response(exc.code or 500, "HTTP_ERROR", exc.description)


@app.errorhandler(Error)
def handle_database_error(exc):
    app.logger.exception("Database error")
    return error_response(
        503,
        "SERVICE_UNAVAILABLE",
        "The notification database is unavailable, please try again"
    )


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    app.logger.exception("Unexpected error")
    return error_response(
        500,
        "INTERNAL_ERROR",
        "Unexpected error in the Notification Service"
    )


@app.get("/health")
def health():
    return jsonify({
        "service": "notification",
        "status": "UP"
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True)
