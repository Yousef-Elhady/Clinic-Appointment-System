from contextlib import contextmanager

import requests
from flask import Flask, jsonify, request
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config import (
    BILLING_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    NOTIFICATION_SERVICE_URL,
    PATIENT_SERVICE_URL,
    PORT,
    REQUEST_TIMEOUT,
    get_db_connection,
)


app = Flask(__name__)
app.json.sort_keys = False


# ApiError class - raise it in an endpoint to return an error
class ApiError(Exception):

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
                          "The appointment database is unavailable, please try again")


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
    return error_response(500, "INTERNAL_ERROR", "Unexpected error in the Appointment Service")


# open_cursor - open the connection and cursor, always close them at the end
@contextmanager
def open_cursor():
    connection = get_db_connection()
    try:
        cursor = connection.cursor(dictionary=True, buffered=True)
        try:
            yield connection, cursor
        finally:
            cursor.close()
    finally:
        connection.close()


def read_json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "VALIDATION_ERROR", "Request body must be a JSON object")
    return body


def positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def get_from_service(url, not_found_message):
    try:
        reply = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "A dependent service is unavailable, please try again")

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", not_found_message)

    if reply.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"A dependent service could not answer (HTTP {reply.status_code})")

    try:
        data = reply.json()
    except ValueError:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "A dependent service sent an unexpected reply")

    if not isinstance(data, dict):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "A dependent service sent an unexpected reply")

    return data


def reserve_slot(slot_id):
    try:
        reply = requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/reserve",
                             timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Doctor Service is unavailable, please try again")

    if reply.status_code == 200:
        return

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")

    if reply.status_code == 409:
        raise ApiError(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")

    raise ApiError(503, "SERVICE_UNAVAILABLE",
                   f"Doctor Service could not reserve the slot (HTTP {reply.status_code})")


def release_slot(slot_id):
    try:
        requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release",
                     timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        app.logger.warning("Could not release slot %s during undo", slot_id)


def cancel_invoice(appointment_id):
    try:
        requests.put(f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel",
                     timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        app.logger.warning("Could not cancel invoice for appointment %s during undo",
                           appointment_id)


def undo_booking(appointment_id, slot_id):
    release_slot(slot_id)
    try:
        with open_cursor() as (connection, cursor):
            cursor.execute(
                "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s",
                (appointment_id,)
            )
            connection.commit()
    except Error:
        app.logger.exception("Could not cancel appointment %s during undo", appointment_id)
    cancel_invoice(appointment_id)


def find_appointment(cursor, appointment_id):
    cursor.execute(
        """
        SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status
        FROM appointments
        WHERE appointment_id = %s
        """,
        (appointment_id,)
    )
    return cursor.fetchone()


def appointment_to_json(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"]
    }


@app.get("/health")
def health():
    return jsonify({
        "service": "appointment",
        "status": "UP"
    }), 200


@app.post("/api/appointments/book")
def book_appointment():
    body = read_json_body()

    patient_id = body.get("patient_id")
    doctor_id = body.get("doctor_id")
    slot_id = body.get("slot_id")
    reason = body.get("reason")

    if not positive_int(patient_id) or not positive_int(doctor_id) or not positive_int(slot_id):
        raise ApiError(400, "VALIDATION_ERROR",
                       "patient_id, doctor_id and slot_id must be positive integers")

    if not isinstance(reason, str) or not reason.strip():
        raise ApiError(400, "VALIDATION_ERROR", "reason is required")

    reason = reason.strip()
    if len(reason) > 255:
        raise ApiError(400, "VALIDATION_ERROR", "reason must be at most 255 characters")

    get_from_service(f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
                     f"Patient {patient_id} not found")

    slot = get_from_service(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}",
                            f"Slot {slot_id} not found")

    if slot.get("doctor_id") != doctor_id:
        raise ApiError(400, "VALIDATION_ERROR",
                       f"Slot {slot_id} does not belong to doctor {doctor_id}")

    doctor = get_from_service(f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
                              f"Doctor {doctor_id} not found")

    if not isinstance(doctor.get("name"), str) or not isinstance(doctor.get("room"), str):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Doctor Service sent an unexpected reply")

    reserve_slot(slot_id)

    # the slot is BOOKED now, if anything fails below we must undo it
    try:
        with open_cursor() as (connection, cursor):
            cursor.execute(
                """
                INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status)
                VALUES (%s, %s, %s, %s, 'CONFIRMED')
                """,
                (patient_id, doctor_id, slot_id, reason)
            )
            appointment_id = cursor.lastrowid
            connection.commit()
    except Exception:
        release_slot(slot_id)
        raise

    try:
        reply = requests.post(
            f"{BILLING_SERVICE_URL}/api/billing/invoices",
            json={
                "appointment_id": appointment_id,
                "patient_id": patient_id,
                "doctor_id": doctor_id
            },
            timeout=REQUEST_TIMEOUT
        )
        if reply.status_code != 201:
            raise ApiError(503, "SERVICE_UNAVAILABLE",
                           "Billing Service could not create the invoice")

        invoice_data = reply.json()
        invoice = {
            "total": round(float(invoice_data["total"]), 2),
            "insurance_covered": round(float(invoice_data["insurance_covered"]), 2),
            "booking_fee": round(float(invoice_data["booking_fee"]), 2)
        }
    except ApiError:
        undo_booking(appointment_id, slot_id)
        raise
    except (requests.RequestException, ValueError, KeyError, TypeError):
        undo_booking(appointment_id, slot_id)
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Billing Service is unavailable, please try again")

    notification = "FAILED"
    try:
        reply = requests.post(
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
            timeout=REQUEST_TIMEOUT
        )
        if reply.status_code in (200, 201):
            notification = "SENT"
    except requests.RequestException:
        app.logger.warning("Notification Service is unavailable for appointment %s",
                           appointment_id)

    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor_id,
            "name": doctor["name"],
            "room": doctor["room"]
        },
        "slot": {
            "slot_id": slot_id,
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time")
        },
        "invoice": invoice,
        "notification": notification
    }), 201


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    with open_cursor() as (_, cursor):
        appointment = find_appointment(cursor, appointment_id)

    if appointment is None:
        raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

    return jsonify(appointment_to_json(appointment)), 200


@app.get("/api/appointments")
def get_patient_appointments():
    raw_patient_id = request.args.get("patient_id")

    if raw_patient_id is None or not raw_patient_id.strip():
        raise ApiError(400, "VALIDATION_ERROR", "patient_id is required")

    try:
        patient_id = int(raw_patient_id.strip())
    except ValueError:
        raise ApiError(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    if patient_id <= 0:
        raise ApiError(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    with open_cursor() as (_, cursor):
        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status
            FROM appointments
            WHERE patient_id = %s
            ORDER BY appointment_id DESC
            """,
            (patient_id,)
        )
        appointments = cursor.fetchall()

    return jsonify([appointment_to_json(row) for row in appointments]), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )
