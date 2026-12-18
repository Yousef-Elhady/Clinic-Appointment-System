# Appointment Service (port 5001)

Books appointments and combines the other services. Owns only the
`appointments` table. Patient, doctor, slot, invoice and notification data
comes from the other services' APIs.

## Run

All services must be running first: Doctor (5002), Billing (5003),
Patient (5004) and Notification (5005), with MySQL loaded from
`database/schema.sql` and `database/sample_data.sql`.

```
cd services/appointment
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The `.env` file in this folder should contain the database password:

```
DB_PASSWORD=your_mysql_password
```

Git ignores `.env`, so the password stays out of the repo. The other
database settings have defaults in `config.py`: `DB_HOST=localhost`,
`DB_PORT=3306`, `DB_USER=clinic_user`, `DB_NAME=clinic_system`.
Service URLs also have defaults in `config.py` and use `127.0.0.1`.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/health` | 200 `{"service": "appointment", "status": "UP"}` | |
| POST | `/api/appointments/book` | 201 booking response (below) | 400 `VALIDATION_ERROR`, 404 `NOT_FOUND`, 409 `SLOT_NOT_AVAILABLE`, 503 `SERVICE_UNAVAILABLE` |
| GET | `/api/appointments/{appointment_id}` | 200 appointment | 404 `NOT_FOUND` |
| GET | `/api/appointments?patient_id={id}` | 200 array, newest first | 400 `VALIDATION_ERROR` |
| PUT | `/api/appointments/{id}/reschedule` (F2, bonus) | 200 updated appointment | 400 `VALIDATION_ERROR`, 404 `NOT_FOUND`, 409 `SLOT_NOT_AVAILABLE`, 409 `INVALID_STATUS`, 503 `SERVICE_UNAVAILABLE` |

Booking body: `patient_id`, `doctor_id`, `slot_id`, `reason` (all required,
IDs must be positive integers, reason must not be empty).

Booking response:

```json
{
  "appointment_id": 15,
  "status": "CONFIRMED",
  "doctor": {"doctor_id": 1, "name": "Dr. Mona Khaled", "room": "A-101"},
  "slot": {"slot_id": 2, "slot_date": "2026-12-27", "start_time": "10:30"},
  "invoice": {"total": 171.0, "insurance_covered": 480.0, "booking_fee": 51.0},
  "notification": "SENT"
}
```

GET one appointment returns `appointment_id`, `patient_id`, `doctor_id`,
`slot_id`, `reason`, `status`.

## How booking works

1. Check the body: IDs are positive integers and reason is not empty.
2. Check the patient exists (Patient Service).
3. Check the slot exists and belongs to this doctor (Doctor Service).
4. Reserve the slot (Doctor Service). If it is taken, return 409.
5. Insert the appointment with status `CONFIRMED`.
6. Create the invoice (Billing Service). If Billing fails, undo: release
   the slot, set the appointment to `CANCELLED`, cancel the invoice if it
   was created, and return 503.
7. Send the confirmation (Notification Service). If that fails, the booking
   still succeeds and the response has `"notification": "FAILED"`.
8. Return 201 with the booking response.

## How reschedule works (F2)

Body: `{"new_slot_id": 12}`. Only a `CONFIRMED` appointment, and only a slot of the same doctor.

1. Validate `new_slot_id`. Load the appointment (404 if missing, 409 `INVALID_STATUS` if not `CONFIRMED`).
2. Read the new slot (404 if missing). If it belongs to another doctor, return 400 before anything is reserved.
3. Reserve the new slot first (Doctor Service). If it is taken, return 409 `SLOT_NOT_AVAILABLE`.
4. Release the old slot. If this fails, undo step 3 (release the new slot).
5. Update `appointments.slot_id`. If this fails, undo steps 4 and 3 (re-reserve the old slot, release the new one).
6. Send a `RESCHEDULED` notification. If it fails, the reschedule still succeeds (`"notification": "FAILED"`).
7. Return 200 with the appointment, `old_slot_id`, the new `slot` and `notification`. The invoice is not touched.

## Notes

- Calls to other services use `timeout=3`. A service that is down gives
  503 `SERVICE_UNAVAILABLE`, never an HTML page.
- SQL uses `%s` placeholders and touches only the `appointments` table.
  Successful INSERT/UPDATE statements call `commit()`.
- Errors always use the standard `{"error": {"code", "message"}}` JSON.

## Tests

Postman collection: `postman/appointment-service.postman_collection.json`.
Run the folders in order: folder 2 registers two test patients and saves
the first free slot of doctor 1 and doctor 2; folder 3 books them.
Each successful booking keeps its slot booked and an invoice, until the
database is reset. To run the collection again, reload
`database/schema.sql` and `database/sample_data.sql`.
