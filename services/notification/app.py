from decimal import Decimal, ROUND_HALF_UP

import requests
from flask import Flask, jsonify, request
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

import config
from config import PORT


app = Flask(__name__)
app.json.sort_keys = False

VALID_TYPES = {"CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"}


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


class ServiceError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@app.errorhandler(ServiceError)
def handle_service_error(exc):
    return error_response(exc.status, exc.code, exc.message)


@app.errorhandler(HTTPException)
def handle_http_error(exc):
    if exc.code == 404:
        return error_response(404, "NOT_FOUND", f"No endpoint at {request.path}")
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


def money(value):
    return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def fetch(service, url, not_found_msg):
    """GET another service. 404 -> 404, anything else wrong -> 503."""
    try:
        r = requests.get(url, timeout=config.TIMEOUT)
    except requests.RequestException:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service is unavailable")
    if r.status_code == 404:
        raise ServiceError(404, "NOT_FOUND", not_found_msg)
    if r.status_code != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service returned an error")
    try:
        return r.json()
    except ValueError:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service sent an invalid reply")


def build_messages(ntype, appt_id, patient, doctor, slot, total):
    first = (patient["name"].split() or ["Patient"])[0]
    d, t = slot["slot_date"], slot["start_time"]
    clinic = config.CLINIC_NAME
    word = {"CONFIRMED": "confirmed", "CANCELLED": "cancelled",
            "COMPLETED": "completed", "RESCHEDULED": "rescheduled"}[ntype]
    subject = f"[{clinic}] Appointment #{appt_id} {word}"

    if ntype == "CONFIRMED":
        body = (f"Dear {first}, your appointment with {doctor['name']} is on "
                f"{d} at {t}, room {doctor['room']}. Amount due: {money(total)} EGP.")
        sms = f"{clinic}: Appt #{appt_id} confirmed {d} {t}. Pay {money(total)} EGP."
    elif ntype == "CANCELLED":
        body = (f"Dear {first}, your appointment with {doctor['name']} on "
                f"{d} at {t} has been cancelled.")
        sms = f"{clinic}: Appt #{appt_id} cancelled ({d} {t})."
    elif ntype == "COMPLETED":
        body = (f"Dear {first}, thank you for visiting {doctor['name']} on {d}. "
                f"Your appointment is now completed.")
        sms = f"{clinic}: Appt #{appt_id} completed. Thank you."
    else:  # RESCHEDULED
        body = (f"Dear {first}, your appointment with {doctor['name']} has been moved to "
                f"{d} at {t}, room {doctor['room']}.")
        sms = f"{clinic}: Appt #{appt_id} rescheduled to {d} {t}."
    return subject, body, sms


@app.post("/api/notifications/send")
def send():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be a JSON object")
    appt_id = data.get("appointment_id")
    ntype = str(data.get("type", "")).upper()

    if not isinstance(appt_id, int) or isinstance(appt_id, bool) or appt_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")
    if ntype not in VALID_TYPES:
        return error_response(400, "VALIDATION_ERROR",
                              "type must be CONFIRMED, CANCELLED, COMPLETED or RESCHEDULED")

    appt = fetch("Appointment", f"{config.APPOINTMENT_URL}/api/appointments/{appt_id}",
                 f"Appointment {appt_id} not found")
    patient = fetch("Patient", f"{config.PATIENT_URL}/api/patients/{appt['patient_id']}",
                    f"Patient {appt['patient_id']} not found")
    doctor = fetch("Doctor & Schedule", f"{config.DOCTOR_URL}/api/doctors/{appt['doctor_id']}",
                   f"Doctor {appt['doctor_id']} not found")
    slot = fetch("Doctor & Schedule", f"{config.DOCTOR_URL}/api/slots/{appt['slot_id']}",
                 f"Slot {appt['slot_id']} not found")

    total = None
    if ntype == "CONFIRMED":
        invoice = fetch("Billing", f"{config.BILLING_URL}/api/billing/invoices/{appt_id}",
                        f"Invoice for appointment {appt_id} not found")
        total = invoice["total"]

    subject, body, sms = build_messages(ntype, appt_id, patient, doctor, slot, total)

    rows = [(appt_id, appt["patient_id"], "EMAIL", ntype, body),
            (appt_id, appt["patient_id"], "SMS", ntype, sms)]
    conn = config.get_db_connection()
    try:
        cur = conn.cursor()
        cur.executemany(
            "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)", rows)
        conn.commit()
    finally:
        conn.close()

    print(f"\nEMAIL TO: {patient['email']}\nSubject: {subject}\nBody: {body}")
    print(f"SMS TO: {patient['phone']} | {sms}\n", flush=True)

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def list_notifications():
    raw = request.args.get("patient_id")
    if raw is None or not raw.isdigit() or int(raw) <= 0:
        return error_response(400, "VALIDATION_ERROR",
                              "patient_id is required and must be a positive integer")

    conn = config.get_db_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at "
            "FROM notification_log WHERE patient_id = %s "
            "ORDER BY sent_at DESC, notification_id DESC", (int(raw),))
        rows = cur.fetchall()
    finally:
        conn.close()

    for r in rows:
        r["sent_at"] = r["sent_at"].strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(rows)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True, threaded=True)