from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

import requests
from flask import Flask, jsonify, request
from mysql.connector import Error, IntegrityError

from config import (
    PORT,
    BOOKING_FEE,
    LOYALTY_THRESHOLD,
    LOYALTY_DISCOUNT_PERCENT,
    DOCTOR_SERVICE_URL,
    PATIENT_SERVICE_URL,
    REQUEST_TIMEOUT,
    get_db_connection,
)

app = Flask(__name__)
app.json.sort_keys = False

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value):
    """Convert a value to a Decimal rounded to 2 decimal places."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def json_money(value):
    """JSON representation of a monetary Decimal."""
    return float(money(value))


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message,
        }
    }), status


def positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def read_json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def call_service(url):

    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        app.logger.warning("Dependency request failed: %s", exc)
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service is unavailable"
        )

    if response.status_code == 404:
        return None, error_response(404, "NOT_FOUND", "Requested record was not found")

    if not response.ok:
        app.logger.warning(
            "Dependency returned HTTP %s for %s", response.status_code, url
        )
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service is unavailable"
        )

    try:
        payload = response.json()
    except ValueError:
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service returned an invalid response"
        )

    if not isinstance(payload, dict):
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service returned an invalid response"
        )

    return payload, None


def fetch_doctor(doctor_id):
    return call_service(f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}")


def fetch_patient(patient_id):
    return call_service(f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}")


def calculate_quote(patient_id, doctor_id):

    doctor, error = fetch_doctor(doctor_id)
    if error:
        return None, error

    patient, error = fetch_patient(patient_id)
    if error:
        return None, error

    try:
        fee = money(doctor["consultation_fee"])
        completed_visits = patient["completed_visits"]
        plan_code = patient.get("insurance_plan_code")
    except (KeyError, TypeError, InvalidOperation, ValueError):
        app.logger.exception("Invalid Doctor or Patient API response")
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service returned invalid data"
        )

    if fee < ZERO or not isinstance(completed_visits, int) or completed_visits < 0:
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "A dependent service returned invalid data"
        )

    discount = ZERO
    if completed_visits >= LOYALTY_THRESHOLD:
        discount = money(
            fee * Decimal(LOYALTY_DISCOUNT_PERCENT) / Decimal("100")
        )

    after_discount = money(fee - discount)
    insurance_covered = ZERO
    plan_name = None

    if plan_code:
        connection = None
        cursor = None
        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT plan_code, plan_name, coverage_percent, max_coverage
                FROM insurance_plans
                WHERE plan_code = %s
                """,
                (plan_code,),
            )
            plan = cursor.fetchone()
        finally:
            if cursor is not None:
                cursor.close()
            if connection is not None and connection.is_connected():
                connection.close()

        if plan is None:
            return None, error_response(
                400, "VALIDATION_ERROR", "Patient has an invalid insurance plan"
            )

        try:
            coverage_percent = Decimal(str(plan["coverage_percent"]))
            max_coverage = money(plan["max_coverage"])
            plan_name = plan["plan_code"]
        except (InvalidOperation, TypeError, KeyError):
            app.logger.exception("Invalid insurance plan data")
            return None, error_response(
                503, "SERVICE_UNAVAILABLE", "Billing insurance plan data is invalid"
            )

        calculated_coverage = (
            after_discount * coverage_percent / Decimal("100")
        )
        insurance_covered = money(min(calculated_coverage, max_coverage))

    booking_fee = money(BOOKING_FEE)
    total = money(after_discount - insurance_covered + booking_fee)

    quote = {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": json_money(fee),
        "loyalty_discount": json_money(discount),
        "insurance_plan": plan_name,
        "insurance_covered": json_money(insurance_covered),
        "booking_fee": json_money(booking_fee),
        "total": json_money(total),
    }
    return quote, None


@app.errorhandler(Error)
def handle_database_error(exc):
    app.logger.exception("Billing database error")
    return error_response(
        503, "SERVICE_UNAVAILABLE", "The billing database is unavailable"
    )


@app.errorhandler(404)
def handle_not_found(exc):
    return error_response(404, "NOT_FOUND", f"No endpoint at {request.path}")


@app.errorhandler(405)
def handle_method_not_allowed(exc):
    return error_response(
        405, "METHOD_NOT_ALLOWED", f"{request.method} is not allowed on {request.path}"
    )


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    app.logger.exception("Unexpected Billing Service error")
    return error_response(
        500, "INTERNAL_ERROR", "Unexpected error in the Billing Service"
    )


@app.get("/health")
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200


@app.get("/api/billing/plans/<string:plan_code>")
def get_insurance_plan(plan_code):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT plan_code, plan_name, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code,),
        )
        plan = cursor.fetchone()

        if plan is None:
            return error_response(404, "NOT_FOUND", "Insurance plan not found")

        return jsonify({
            "plan_code": plan["plan_code"],
            "plan_name": plan["plan_name"],
            "coverage_percent": float(plan["coverage_percent"]),
            "max_coverage": json_money(plan["max_coverage"]),
        }), 200
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.post("/api/billing/quote")
def create_quote():
    data = read_json_object()
    if data is None:
        return error_response(400, "VALIDATION_ERROR", "A JSON object is required")

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")

    if not positive_int(patient_id) or not positive_int(doctor_id):
        return error_response(
            400, "VALIDATION_ERROR",
            "patient_id and doctor_id must be positive integers"
        )

    quote, error = calculate_quote(patient_id, doctor_id)
    if error:
        return error

    return jsonify(quote), 200


@app.post("/api/billing/invoices")
def create_invoice():
    data = read_json_object()
    if data is None:
        return error_response(400, "VALIDATION_ERROR", "A JSON object is required")

    appointment_id = data.get("appointment_id")
    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")

    if (
        not positive_int(appointment_id)
        or not positive_int(patient_id)
        or not positive_int(doctor_id)
    ):
        return error_response(
            400, "VALIDATION_ERROR",
            "appointment_id, patient_id and doctor_id must be positive integers"
        )

    quote, error = calculate_quote(patient_id, doctor_id)
    if error:
        return error

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            INSERT INTO invoices (
                appointment_id, patient_id, consultation_fee,
                loyalty_discount, insurance_covered, booking_fee, total, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'ISSUED')
            """,
            (
                appointment_id,
                patient_id,
                quote["consultation_fee"],
                quote["loyalty_discount"],
                quote["insurance_covered"],
                quote["booking_fee"],
                quote["total"],
            ),
        )
        invoice_id = cursor.lastrowid
        connection.commit()

        cursor.execute(
            "SELECT * FROM invoices WHERE invoice_id = %s",
            (invoice_id,),
        )
        invoice = cursor.fetchone()

        return jsonify(serialize_invoice(invoice)), 201

    except IntegrityError:
        if connection is not None:
            connection.rollback()
        return error_response(
            409, "INVALID_STATUS",
            "An invoice already exists for this appointment"
        )
    except Exception:
        if connection is not None:
            connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


def serialize_invoice(invoice):
    return {
        "invoice_id": invoice["invoice_id"],
        "appointment_id": invoice["appointment_id"],
        "patient_id": invoice["patient_id"],
        "consultation_fee": json_money(invoice["consultation_fee"]),
        "loyalty_discount": json_money(invoice["loyalty_discount"]),
        "insurance_covered": json_money(invoice["insurance_covered"]),
        "booking_fee": json_money(invoice["booking_fee"]),
        "total": json_money(invoice["total"]),
        "status": invoice["status"],
    }


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        invoice = cursor.fetchone()

        if invoice is None:
            return error_response(404, "NOT_FOUND", "Invoice not found")

        return jsonify(serialize_invoice(invoice)), 200
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s FOR UPDATE",
            (appointment_id,),
        )
        invoice = cursor.fetchone()

        if invoice is None:
            return error_response(404, "NOT_FOUND", "Invoice not found")

        if invoice["status"] != "ISSUED":
            return error_response(
                409, "INVALID_STATUS", "Only an ISSUED invoice can be cancelled"
            )

        cursor.execute(
            """
            UPDATE invoices
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'ISSUED'
            """,
            (appointment_id,),
        )
        connection.commit()

        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        updated_invoice = cursor.fetchone()

        return jsonify(serialize_invoice(updated_invoice)), 200
    except Exception:
        if connection is not None:
            connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
