from flask import Flask, jsonify, request
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config import PORT, get_db_connection


app = Flask(__name__)
app.json.sort_keys = False


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


@app.errorhandler(Error)
def handle_database_error(exc):
    app.logger.exception("Database error")
    return error_response(503, "SERVICE_UNAVAILABLE",
                          "The billing database is unavailable, please try again")


@app.errorhandler(HTTPException)
def handle_http_error(exc):
    if exc.code == 404:
        return error_response(404, "NOT_FOUND", f"No endpoint at {request.path}")
    if exc.code == 405:
        return error_response(405, "METHOD_NOT_ALLOWED",
                              f"{request.method} is not allowed on {request.path}")
    if exc.code == 400:
        return error_response(400, "VALIDATION_ERROR", exc.description)
    return error_response(exc.code, "HTTP_ERROR", exc.description)


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    app.logger.exception("Unexpected error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected error in the Billing Service")


@app.get("/health")
def health():
    return jsonify({
        "service": "billing",
        "status": "UP"
    }), 200


@app.get("/api/billing/plans/<string:plan_code>")
def get_insurance_plan(plan_code):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                plan_code,
                plan_name,
                coverage_percent,
                max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
        """

        cursor.execute(query, (plan_code,))
        plan = cursor.fetchone()

        if plan is None:
            return jsonify({
                "error": {
                    "code": "NOT_FOUND",
                    "message": "Insurance plan not found"
                }
            }), 404

        return jsonify({
            "plan_code": plan["plan_code"],
            "plan_name": plan["plan_name"],
            "coverage_percent": float(plan["coverage_percent"]),
            "max_coverage": float(plan["max_coverage"])
        }), 200

    except Error:
        app.logger.exception("Database error")

        return jsonify({
        "error": {
            "code": "SERVICE_UNAVAILABLE",
            "message": "Service is temporarily unavailable"
        }
    }), 503

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )