from contextlib import contextmanager
from datetime import datetime

from flask import Flask, jsonify, request
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config import PORT, get_db_connection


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
                          "The doctor database is unavailable, please try again")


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
    return error_response(500, "INTERNAL_ERROR", "Unexpected error in the Doctor Service")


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


def doctor_to_json(row):
    # fee from MySQL is Decimal, float() makes it a normal JSON number
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": round(float(row["consultation_fee"]), 2),
        "room": row["room"]
    }


def slot_to_json(row):
    # convert the date to YYYY-MM-DD and the time to HH:MM
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),
        "start_time": (datetime.min + row["start_time"]).strftime("%H:%M"),
        "status": row["status"]
    }


def find_doctor(cursor, doctor_id):
    cursor.execute(
        """
        SELECT doctor_id, name, specialty, consultation_fee, room
        FROM doctors
        WHERE doctor_id = %s
        """,
        (doctor_id,)
    )
    return cursor.fetchone()


def find_slot(cursor, slot_id):
    cursor.execute(
        """
        SELECT slot_id, doctor_id, slot_date, start_time, status
        FROM slots
        WHERE slot_id = %s
        """,
        (slot_id,)
    )
    return cursor.fetchone()


@app.get("/health")
def health():
    return jsonify({
        "service": "doctor",
        "status": "UP"
    }), 200


@app.get("/api/doctors")
def get_doctors():
    specialty = request.args.get("specialty")
    specialty = specialty.strip() if specialty is not None else ""

    with open_cursor() as (_, cursor):
        if specialty:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                WHERE specialty = %s
                """,
                (specialty,)
            )
        else:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                """
            )
        doctors = cursor.fetchall()

    return jsonify([doctor_to_json(row) for row in doctors]), 200


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    with open_cursor() as (_, cursor):
        doctor = find_doctor(cursor, doctor_id)

    if doctor is None:
        raise ApiError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")

    return jsonify(doctor_to_json(doctor)), 200


@app.get("/api/doctors/<int:doctor_id>/slots")
def get_doctor_slots(doctor_id):
    date_param = request.args.get("date")
    slot_date = None

    if date_param is not None:
        date_param = date_param.strip()
        try:
            parsed = datetime.strptime(date_param, "%Y-%m-%d").date()
        except ValueError:
            raise ApiError(400, "VALIDATION_ERROR",
                           "date must be in YYYY-MM-DD format")
        # the date must be in YYYY-MM-DD format
        if parsed.strftime("%Y-%m-%d") != date_param:
            raise ApiError(400, "VALIDATION_ERROR",
                           "date must be in YYYY-MM-DD format")
        slot_date = parsed

    with open_cursor() as (_, cursor):
        doctor = find_doctor(cursor, doctor_id)

        if doctor is None:
            raise ApiError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")

        if slot_date is not None:
            cursor.execute(
                """
                SELECT slot_id, doctor_id, slot_date, start_time, status
                FROM slots
                WHERE doctor_id = %s
                  AND status = 'AVAILABLE'
                  AND slot_date = %s
                ORDER BY slot_date ASC, start_time ASC
                """,
                (doctor_id, slot_date)
            )
        else:
            cursor.execute(
                """
                SELECT slot_id, doctor_id, slot_date, start_time, status
                FROM slots
                WHERE doctor_id = %s
                  AND status = 'AVAILABLE'
                ORDER BY slot_date ASC, start_time ASC
                """,
                (doctor_id,)
            )
        slots = cursor.fetchall()

    return jsonify([slot_to_json(row) for row in slots]), 200


@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    with open_cursor() as (_, cursor):
        slot = find_slot(cursor, slot_id)

    if slot is None:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")

    return jsonify(slot_to_json(slot)), 200


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id):
    with open_cursor() as (connection, cursor):
        # Only change the slot if it is still AVAILABLE (atomic update)
        cursor.execute(
            """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s
              AND status = 'AVAILABLE'
            """,
            (slot_id,)
        )

        # cursor.rowcount counts the rows changed, 0 means unsuccessful
        if cursor.rowcount == 1:
            connection.commit()
            slot = find_slot(cursor, slot_id)
            return jsonify(slot_to_json(slot)), 200

        # unsuccessful: check if the slot is missing or already BOOKED
        slot = find_slot(cursor, slot_id)

    if slot is None:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")

    raise ApiError(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    with open_cursor() as (connection, cursor):
        cursor.execute(
            """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s
              AND status = 'BOOKED'
            """,
            (slot_id,)
        )

        # cursor.rowcount counts the rows changed, 0 means unsuccessful
        if cursor.rowcount == 1:
            connection.commit()
            slot = find_slot(cursor, slot_id)
            return jsonify(slot_to_json(slot)), 200

        # unsuccessful: check if the slot is missing or not BOOKED
        slot = find_slot(cursor, slot_id)

    if slot is None:
        raise ApiError(404, "NOT_FOUND", f"Slot {slot_id} not found")

    raise ApiError(409, "INVALID_STATUS", f"Slot {slot_id} is not booked")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=True
    )
