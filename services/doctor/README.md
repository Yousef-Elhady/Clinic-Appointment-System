# Doctor & Schedule Service (port 5002)

Owner: Member 2 — Doctor & Schedule Service (Phase 1).

Lists doctors and their appointment slots, and reserves/releases slots.
It owns only the `doctors` and `slots` tables and does not call any other service.

## Run

```
cd services/doctor
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Database settings come from a `.env` file in this folder, which git ignores. Create it with at least
`DB_PASSWORD=your_mysql_password`. `DB_HOST`, `DB_PORT`, `DB_USER` and `DB_NAME` default to
`localhost`, `3306`, `clinic_user` and `clinic_system`.

MySQL must have `database/schema.sql` and `database/sample_data.sql` loaded.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/health` | 200 `{"service": "doctor", "status": "UP"}` | |
| GET | `/api/doctors` (optional `?specialty=Cardiology`) | 200 array of doctors | 503 `SERVICE_UNAVAILABLE` |
| GET | `/api/doctors/{doctor_id}` | 200 doctor | 404 `NOT_FOUND` |
| GET | `/api/doctors/{doctor_id}/slots` (optional `?date=2026-12-27`) | 200 array of AVAILABLE slots, sorted by date then time | 400 `VALIDATION_ERROR`, 404 `NOT_FOUND` |
| GET | `/api/slots/{slot_id}` | 200 slot (also when BOOKED) | 404 `NOT_FOUND` |
| PUT | `/api/slots/{slot_id}/reserve` | 200 slot with status `BOOKED` | 404 `NOT_FOUND`, 409 `SLOT_NOT_AVAILABLE` |
| PUT | `/api/slots/{slot_id}/release` | 200 slot with status `AVAILABLE` | 404 `NOT_FOUND`, 409 `INVALID_STATUS` |

Doctor JSON: `{"doctor_id", "name", "specialty", "consultation_fee" (number), "room"}`.
Slot JSON: `{"slot_id", "doctor_id", "slot_date" (YYYY-MM-DD), "start_time" (HH:MM), "status"}`.

## Rules it follows

- Parameterized SQL only (`%s` placeholders); every error returns the standard
  `{"error": {"code", "message"}}` JSON, never an HTML page.
- MySQL `DECIMAL` fees are converted with `float()`, `DATE` with `isoformat()`, and `TIME`
  (returned as `timedelta`) with `(datetime.min + value).strftime("%H:%M")`.
- Reserve is a single atomic update (`... WHERE slot_id = %s AND status = 'AVAILABLE'`) followed by
  a `rowcount` check, so two simultaneous requests cannot both reserve the same slot.
  Release is the same pattern in the other direction. Successful updates are committed.

## Tests

`postman/doctor-service.postman_collection.json`: 21 requests in 5 folders. Run them in order with
the Collection Runner while MySQL is loaded. Folder 5 reserves slot 4 and releases it again at the
end, so the run can be repeated. IDs come from `database/sample_data.sql`.
