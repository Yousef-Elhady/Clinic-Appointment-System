import re
from contextlib import contextmanager
from urllib.parse import quote

import requests
from flask import Flask, jsonify, request
from mysql.connector import Error, IntegrityError, errorcode
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from config import (
    APPOINTMENT_SERVICE_URL,
    BILLING_SERVICE_URL,
    PORT,
    REQUEST_TIMEOUT,
    get_db_connection,
)


app = Flask(__name__)
app.json.sort_keys = False

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+")
PHONE_PATTERN = re.compile(r"01[0-9]{9}")
PLAN_CODE_PATTERN = re.compile(r"[A-Za-z0-9_]{1,20}")

SELECT_PROFILE_SQL = """
    SELECT
        patient_id,
        name,
        email,
        phone,
        insurance_plan_code,
        completed_visits
    FROM patients
    WHERE patient_id = %s
"""


class ApiError(Exception):
    """Raised anywhere in a request to answer with the standard JSON error body."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


@app.errorhandler(ApiError)
def handle_api_error(exc):
    return error_response(exc.status, exc.code, exc.message)


@app.errorhandler(Error)
def handle_database_error(exc):
    app.logger.exception("Database error")
    return error_response(503, "SERVICE_UNAVAILABLE",
                          "The patient database is unavailable, please try again")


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
    return error_response(500, "INTERNAL_ERROR", "Unexpected error in the Patient Service")


@contextmanager
def open_cursor():
    """Open a connection and a dictionary cursor, and always close both."""
    connection = get_db_connection()
    try:
        cursor = connection.cursor(dictionary=True, buffered=True)
        try:
            yield connection, cursor
        finally:
            cursor.close()
    finally:
        connection.close()


def find_patient(cursor, patient_id):
    """Return the patient's public profile (never the password hash), or None."""
    cursor.execute(SELECT_PROFILE_SQL, (patient_id,))
    return cursor.fetchone()


def read_json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "VALIDATION_ERROR", "Request body must be a JSON object")
    return body


def text_field(body, field):
    value = body.get(field)
    return value.strip() if isinstance(value, str) else ""


def verify_insurance_plan(plan_code):
    """Ask the Billing Service whether the plan exists and return its official code."""
    url = f"{BILLING_SERVICE_URL}/api/billing/plans/{quote(plan_code, safe='')}"

    try:
        reply = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Billing Service is unavailable, so the insurance plan cannot be checked. "
                       "Please try again")

    if reply.status_code == 404:
        raise ApiError(400, "VALIDATION_ERROR", f"Insurance plan {plan_code} does not exist")

    if reply.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"Billing Service could not check the insurance plan (HTTP {reply.status_code})")

    try:
        return reply.json()["plan_code"]
    except (ValueError, KeyError, TypeError):
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Billing Service sent an unexpected reply")


@app.get("/health")
def health():
    return jsonify({
        "service": "patient",
        "status": "UP"
    }), 200


@app.post("/api/patients/register")
def register_patient():
    body = read_json_body()

    name = text_field(body, "name")
    email = text_field(body, "email").lower()
    phone = text_field(body, "phone")
    password = body.get("password")
    plan_code = body.get("insurance_plan_code")

    problems = []

    if not name:
        problems.append("Name must not be empty")
    elif len(name) > 100:
        problems.append("Name must be at most 100 characters")

    if not EMAIL_PATTERN.fullmatch(email):
        problems.append("Email must be a valid address containing @")
    elif len(email) > 100:
        problems.append("Email must be at most 100 characters")

    if not PHONE_PATTERN.fullmatch(phone):
        problems.append("Phone must be 11 digits starting with 01")

    if not isinstance(password, str) or len(password) < 6:
        problems.append("Password must be at least 6 characters")

    if plan_code is not None and not isinstance(plan_code, str):
        problems.append("Insurance plan code must be text")
    else:
        plan_code = (plan_code or "").strip() or None
        if plan_code is not None and not PLAN_CODE_PATTERN.fullmatch(plan_code):
            problems.append(f"Insurance plan {plan_code} does not exist")

    if problems:
        raise ApiError(400, "VALIDATION_ERROR", "; ".join(problems))

    if plan_code is not None:
        plan_code = verify_insurance_plan(plan_code)

    password_hash = generate_password_hash(password)

    with open_cursor() as (connection, cursor):
        try:
            cursor.execute(
                """
                INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (name, email, phone, password_hash, plan_code)
            )
        except IntegrityError as exc:
            if exc.errno == errorcode.ER_DUP_ENTRY:
                raise ApiError(409, "EMAIL_EXISTS", f"An account with email {email} already exists")
            raise

        connection.commit()
        patient = find_patient(cursor, cursor.lastrowid)

    return jsonify(patient), 201


@app.post("/api/patients/login")
def login_patient():
    body = read_json_body()

    email = text_field(body, "email").lower()
    password = body.get("password")

    if not email or not isinstance(password, str) or not password:
        raise ApiError(400, "VALIDATION_ERROR", "Email and password are required")

    with open_cursor() as (_, cursor):
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email,)
        )
        row = cursor.fetchone()

    if row is None or not check_password_hash(row["password_hash"], password):
        raise ApiError(401, "INVALID_CREDENTIALS", "Wrong email or password")

    return jsonify({
        "patient_id": row["patient_id"],
        "name": row["name"]
    }), 200


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    with open_cursor() as (_, cursor):
        patient = find_patient(cursor, patient_id)

    if patient is None:
        raise ApiError(404, "NOT_FOUND", f"Patient {patient_id} not found")

    return jsonify(patient), 200


@app.put("/api/patients/<int:patient_id>/visits")
def add_completed_visit(patient_id):
    with open_cursor() as (connection, cursor):
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 WHERE patient_id = %s",
            (patient_id,)
        )

        if cursor.rowcount == 0:
            raise ApiError(404, "NOT_FOUND", f"Patient {patient_id} not found")

        connection.commit()
        patient = find_patient(cursor, patient_id)

    return jsonify(patient), 200


@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    with open_cursor() as (_, cursor):
        patient = find_patient(cursor, patient_id)

    if patient is None:
        raise ApiError(404, "NOT_FOUND", f"Patient {patient_id} not found")

    try:
        reply = requests.get(
            f"{APPOINTMENT_SERVICE_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=REQUEST_TIMEOUT
        )
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Appointment Service is unavailable, please try again")

    if reply.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"Appointment Service could not list appointments (HTTP {reply.status_code})")

    try:
        data = reply.json()
    except ValueError:
        data = None

    appointments = data.get("appointments") if isinstance(data, dict) else data
    if not isinstance(appointments, list):
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Appointment Service sent an unexpected reply")

    patient["appointments"] = appointments
    return jsonify(patient), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )
