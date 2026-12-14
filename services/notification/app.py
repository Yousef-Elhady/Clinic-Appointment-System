from contextlib import contextmanager

import requests
from flask import Flask, jsonify, request
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config import (
    APPOINTMENT_SERVICE_URL,
    BILLING_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    PATIENT_SERVICE_URL,
    PORT,
    REQUEST_TIMEOUT,
    get_db_connection,
)


app = Flask(__name__)
app.json.sort_keys = False

CLINIC_NAME = "MediBook-31"
TYPES = {"CONFIRMED": "confirmed", "CANCELLED": "cancelled", "COMPLETED": "completed"}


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
                          "The notification database is unavailable, please try again")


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
    return error_response(500, "INTERNAL_ERROR", "Unexpected error in the Notification Service")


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


def notification_to_json(row):
    sent_at = row["sent_at"]
    if sent_at is not None and hasattr(sent_at, "isoformat"):
        sent_at = sent_at.isoformat()
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": sent_at
    }


@app.get("/health")
def health():
    return jsonify({
        "service": "notification",
        "status": "UP"
    }), 200


@app.post("/api/notifications/send")
def send_notification():
    body = read_json_body()

    appointment_id = body.get("appointment_id")
    notification_type = body.get("type")

    if not positive_int(appointment_id):
        raise ApiError(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")

    if notification_type not in TYPES:
        raise ApiError(400, "VALIDATION_ERROR",
                       "type must be CONFIRMED, CANCELLED or COMPLETED")

    appointment = get_from_service(
        f"{APPOINTMENT_SERVICE_URL}/api/appointments/{appointment_id}",
        f"Appointment {appointment_id} not found")

    patient_id = appointment.get("patient_id")
    doctor_id = appointment.get("doctor_id")
    slot_id = appointment.get("slot_id")

    if not positive_int(patient_id) or not positive_int(doctor_id) or not positive_int(slot_id):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Appointment Service sent an unexpected reply")

    patient = get_from_service(f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
                               f"Patient {patient_id} not found")

    doctor = get_from_service(f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
                              f"Doctor {doctor_id} not found")

    slot = get_from_service(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}",
                            f"Slot {slot_id} not found")

    total_text = ""
    if notification_type == "CONFIRMED":
        invoice = get_from_service(
            f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}",
            f"Invoice for appointment {appointment_id} not found")
        try:
            total_text = f"{float(invoice['total']):.2f} EGP"
        except (KeyError, TypeError, ValueError):
            raise ApiError(503, "SERVICE_UNAVAILABLE",
                           "Billing Service sent an unexpected reply")

    first_name = str(patient.get("name", "")).strip().split(" ")[0]
    word = TYPES[notification_type]
    date_text = slot.get("slot_date")
    time_text = slot.get("start_time")
    doctor_name = doctor.get("name")
    room = doctor.get("room")

    if notification_type == "CONFIRMED":
        email_body = (f"Dear {first_name}, your appointment with {doctor_name} is on "
                      f"{date_text} at {time_text}, room {room}. Amount due: {total_text}.")
        sms_text = (f"{CLINIC_NAME}: Appt #{appointment_id} confirmed "
                    f"{date_text} {time_text}. Pay {total_text}.")
    else:
        email_body = (f"Dear {first_name}, your appointment with {doctor_name} is on "
                      f"{date_text} at {time_text}, room {room} was {word}.")
        sms_text = (f"{CLINIC_NAME}: Appt #{appointment_id} {word} "
                    f"{date_text} {time_text}.")

    print(f"EMAIL TO: {patient.get('email')}")
    print(f"Subject: [{CLINIC_NAME}] Appointment #{appointment_id} {word}")
    print(f"Body: {email_body}")
    print(f"SMS TO: {patient.get('phone')} | {sms_text}")

    with open_cursor() as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO notification_log (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, 'EMAIL', %s, %s)
            """,
            (appointment_id, patient_id, notification_type, email_body)
        )
        cursor.execute(
            """
            INSERT INTO notification_log (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, 'SMS', %s, %s)
            """,
            (appointment_id, patient_id, notification_type, sms_text)
        )
        connection.commit()

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def get_patient_notifications():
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
            SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at
            FROM notification_log
            WHERE patient_id = %s
            ORDER BY notification_id DESC
            """,
            (patient_id,)
        )
        notifications = cursor.fetchall()

    return jsonify([notification_to_json(row) for row in notifications]), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )
