import os

from flask import Flask, jsonify
from mysql.connector import Error

from config import get_db_connection


app = Flask(__name__)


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
                "code": "DATABASE_ERROR",
                "message": "Unable to retrieve insurance plan"
            }
        }), 503

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5003))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=True
    )