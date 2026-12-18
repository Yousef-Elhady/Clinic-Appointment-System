from contextlib import contextmanager
from datetime import datetime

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


def parse_positive_int_param(raw_value, field_name):
    if raw_value is None or not raw_value.strip():
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} is required")
    try:
        value = int(raw_value.strip())
    except ValueError:
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be a positive integer")
    if value <= 0:
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be a positive integer")
    return value


def get_from_service(url, not_found_message, service_name="A dependent service"):
    try:
        reply = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"{service_name} is unavailable, please try again")

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", not_found_message)

    if reply.status_code != 200:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"{service_name} could not answer (HTTP {reply.status_code})")

    try:
        data = reply.json()
    except ValueError:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"{service_name} sent an unexpected reply")

    if not isinstance(data, dict):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       f"{service_name} sent an unexpected reply")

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
        reply = requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release",
                             timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Doctor Service is unavailable, please try again")

    if reply.status_code == 200:
        return

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")

    if reply.status_code == 409:
        raise ApiError(409, "INVALID_STATUS", f"Slot {slot_id} is not booked")

    raise ApiError(503, "SERVICE_UNAVAILABLE",
                   f"Doctor Service could not release the slot (HTTP {reply.status_code})")


def cancel_invoice(appointment_id):
    try:
        reply = requests.put(f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel",
                             timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Billing Service is unavailable, please try again")

    if reply.status_code == 200:
        return

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Invoice for appointment {appointment_id} not found")

    if reply.status_code == 409:
        raise ApiError(409, "INVALID_STATUS",
                       f"Invoice for appointment {appointment_id} is not cancellable")

    raise ApiError(503, "SERVICE_UNAVAILABLE",
                   f"Billing Service could not cancel the invoice (HTTP {reply.status_code})")


def add_patient_visit(patient_id):
    try:
        reply = requests.put(f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}/visits",
                             timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Patient Service is unavailable, please try again")

    if reply.status_code == 200:
        return

    if reply.status_code == 404:
        raise ApiError(404, "NOT_FOUND", f"Patient {patient_id} not found")

    raise ApiError(503, "SERVICE_UNAVAILABLE",
                   f"Patient Service could not update visits (HTTP {reply.status_code})")


def send_notification(appointment_id, notification_type):
    try:
        reply = requests.post(
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": notification_type},
            timeout=REQUEST_TIMEOUT
        )
        if reply.status_code in (200, 201):
            return "SENT"
    except requests.RequestException:
        app.logger.warning("Notification Service is unavailable for appointment %s",
                           appointment_id)
    return "FAILED"


def undo_booking(appointment_id, slot_id):
    try:
        requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release",
                     timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        app.logger.warning("Could not release slot %s during undo", slot_id)

    try:
        with open_cursor() as (connection, cursor):
            cursor.execute(
                "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s",
                (appointment_id,)
            )
            connection.commit()
    except Error:
        app.logger.exception("Could not cancel appointment %s during undo", appointment_id)

    try:
        requests.put(f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel",
                     timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        app.logger.warning("Could not cancel invoice for appointment %s during undo",
                           appointment_id)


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
                     f"Patient {patient_id} not found", "Patient Service")

    slot = get_from_service(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}",
                            f"Slot {slot_id} not found", "Doctor Service")

    if slot.get("doctor_id") != doctor_id:
        raise ApiError(400, "VALIDATION_ERROR",
                       f"Slot {slot_id} does not belong to doctor {doctor_id}")

    if slot.get("status") != "AVAILABLE":
        raise ApiError(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")

    doctor = get_from_service(f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
                              f"Doctor {doctor_id} not found", "Doctor Service")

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
        try:
            requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release",
                         timeout=REQUEST_TIMEOUT)
        except requests.RequestException:
            app.logger.warning("Could not release slot %s after DB insert failure", slot_id)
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

    notification = send_notification(appointment_id, "CONFIRMED")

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
def list_appointments():
    raw_patient_id = request.args.get("patient_id")
    raw_doctor_id = request.args.get("doctor_id")
    raw_date = request.args.get("date")

    # Dashboard query for F1: ?doctor_id=...&date=YYYY-MM-DD
    if raw_doctor_id is not None or raw_date is not None:
        doctor_id = parse_positive_int_param(raw_doctor_id, "doctor_id")
        if raw_date is None or not raw_date.strip():
            raise ApiError(400, "VALIDATION_ERROR", "date is required")

        date_text = raw_date.strip()
        try:
            parsed_date = datetime.strptime(date_text, "%Y-%m-%d").date()
        except ValueError:
            raise ApiError(400, "VALIDATION_ERROR", "date must be in YYYY-MM-DD format")
        if parsed_date.strftime("%Y-%m-%d") != date_text:
            raise ApiError(400, "VALIDATION_ERROR", "date must be in YYYY-MM-DD format")

        # Make sure doctor exists (clean 404/503)
        get_from_service(f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
                         f"Doctor {doctor_id} not found", "Doctor Service")

        with open_cursor() as (_, cursor):
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status
                FROM appointments
                WHERE doctor_id = %s
                ORDER BY appointment_id DESC
                """,
                (doctor_id,)
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            slot = get_from_service(f"{DOCTOR_SERVICE_URL}/api/slots/{row['slot_id']}",
                                    f"Slot {row['slot_id']} not found", "Doctor Service")
            if slot.get("slot_date") != date_text:
                continue

            patient = get_from_service(f"{PATIENT_SERVICE_URL}/api/patients/{row['patient_id']}",
                                       f"Patient {row['patient_id']} not found", "Patient Service")

            result.append({
                "appointment_id": row["appointment_id"],
                "patient_name": patient.get("name"),
                "slot_date": slot.get("slot_date"),
                "start_time": slot.get("start_time"),
                "status": row["status"],
                "reason": row["reason"]
            })

        return jsonify(result), 200

    if raw_patient_id is None:
        raise ApiError(400, "VALIDATION_ERROR", "patient_id is required")

    patient_id = parse_positive_int_param(raw_patient_id, "patient_id")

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


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    with open_cursor() as (connection, cursor):
        appointment = find_appointment(cursor, appointment_id)

        if appointment is None:
            raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

        if appointment["status"] != "CONFIRMED":
            raise ApiError(409, "INVALID_STATUS", "Only a CONFIRMED appointment can be cancelled")

        cursor.execute(
            """
            UPDATE appointments
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'CONFIRMED'
            """,
            (appointment_id,)
        )
        if cursor.rowcount != 1:
            connection.rollback()
            raise ApiError(409, "INVALID_STATUS", "Only a CONFIRMED appointment can be cancelled")
        connection.commit()

    try:
        release_slot(appointment["slot_id"])
    except ApiError:
        try:
            with open_cursor() as (connection, cursor):
                cursor.execute(
                    "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s",
                    (appointment_id,)
                )
                connection.commit()
        except Error:
            app.logger.exception("Could not roll back appointment %s after release failure",
                                 appointment_id)
        raise

    try:
        cancel_invoice(appointment_id)
    except ApiError:
        try:
            requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{appointment['slot_id']}/reserve",
                         timeout=REQUEST_TIMEOUT)
        except requests.RequestException:
            app.logger.warning("Could not re-reserve slot %s during cancel rollback",
                               appointment["slot_id"])
        try:
            with open_cursor() as (connection, cursor):
                cursor.execute(
                    "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s",
                    (appointment_id,)
                )
                connection.commit()
        except Error:
            app.logger.exception("Could not roll back appointment %s after invoice cancel failure",
                                 appointment_id)
        raise

    notification = send_notification(appointment_id, "CANCELLED")

    with open_cursor() as (_, cursor):
        updated = find_appointment(cursor, appointment_id)

    result = appointment_to_json(updated)
    result["notification"] = notification
    return jsonify(result), 200


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    with open_cursor() as (connection, cursor):
        appointment = find_appointment(cursor, appointment_id)

        if appointment is None:
            raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

        if appointment["status"] != "CONFIRMED":
            raise ApiError(409, "INVALID_STATUS", "Only a CONFIRMED appointment can be completed")

        cursor.execute(
            """
            UPDATE appointments
            SET status = 'COMPLETED'
            WHERE appointment_id = %s AND status = 'CONFIRMED'
            """,
            (appointment_id,)
        )
        if cursor.rowcount != 1:
            connection.rollback()
            raise ApiError(409, "INVALID_STATUS", "Only a CONFIRMED appointment can be completed")
        connection.commit()

    try:
        add_patient_visit(appointment["patient_id"])
    except ApiError:
        try:
            with open_cursor() as (connection, cursor):
                cursor.execute(
                    "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s",
                    (appointment_id,)
                )
                connection.commit()
        except Error:
            app.logger.exception("Could not roll back appointment %s after visit update failure",
                                 appointment_id)
        raise

    notification = send_notification(appointment_id, "COMPLETED")

    with open_cursor() as (_, cursor):
        updated = find_appointment(cursor, appointment_id)

    result = appointment_to_json(updated)
    result["notification"] = notification
    return jsonify(result), 200



def best_effort_slot_call(slot_id, action):
    """Used only while undoing a failed reschedule. Never raises, only logs."""
    try:
        reply = requests.put(f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/{action}",
                             timeout=REQUEST_TIMEOUT)
        if reply.status_code != 200:
            app.logger.warning("Undo: %s of slot %s answered HTTP %s",
                               action, slot_id, reply.status_code)
            return False
        return True
    except requests.RequestException:
        app.logger.warning("Undo: could not %s slot %s (Doctor Service unavailable)",
                           action, slot_id)
        return False


@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    body = read_json_body()
    new_slot_id = body.get("new_slot_id")
    if not positive_int(new_slot_id):
        raise ApiError(400, "VALIDATION_ERROR", "new_slot_id must be a positive integer")

    with open_cursor() as (_, cursor):
        appointment = find_appointment(cursor, appointment_id)

    if appointment is None:
        raise ApiError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

    if appointment["status"] != "CONFIRMED":
        raise ApiError(409, "INVALID_STATUS", "Only a CONFIRMED appointment can be rescheduled")

    old_slot_id = appointment["slot_id"]

    new_slot = get_from_service(f"{DOCTOR_SERVICE_URL}/api/slots/{new_slot_id}",
                                f"Slot {new_slot_id} not found", "Doctor Service")

    if new_slot.get("doctor_id") != appointment["doctor_id"]:
        raise ApiError(400, "VALIDATION_ERROR",
                       f"Slot {new_slot_id} does not belong to doctor {appointment['doctor_id']}; "
                       "an appointment can only be moved to another slot of the same doctor")


    reserve_slot(new_slot_id)

    try:
        release_slot(old_slot_id)
    except ApiError:
        best_effort_slot_call(new_slot_id, "release")
        raise


    try:
        with open_cursor() as (connection, cursor):
            cursor.execute(
                """
                UPDATE appointments
                SET slot_id = %s
                WHERE appointment_id = %s AND slot_id = %s AND status = 'CONFIRMED'
                """,
                (new_slot_id, appointment_id, old_slot_id)
            )
            changed = cursor.rowcount
            connection.commit()
    except Error:
        best_effort_slot_call(old_slot_id, "reserve")
        best_effort_slot_call(new_slot_id, "release")
        raise

    if changed != 1:
        best_effort_slot_call(old_slot_id, "reserve")
        best_effort_slot_call(new_slot_id, "release")
        raise ApiError(409, "INVALID_STATUS",
                       "The appointment changed while it was being rescheduled")

    
    notification = send_notification(appointment_id, "RESCHEDULED")

    with open_cursor() as (_, cursor):
        updated = find_appointment(cursor, appointment_id)

    result = appointment_to_json(updated)
    result["old_slot_id"] = old_slot_id
    result["slot"] = {
        "slot_id": new_slot_id,
        "slot_date": new_slot.get("slot_date"),
        "start_time": new_slot.get("start_time")
    }
    result["notification"] = notification
    return jsonify(result), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )
