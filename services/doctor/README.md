# Doctor & Schedule Service (port 5002)

Lists doctors and their available slots, and reserves/releases slots.
Uses only the `doctors` and `slots` tables. Does not call other services.

## Run

```
cd services/doctor
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

MySQL must have `database/schema.sql` and `database/sample_data.sql` loaded first.

The `.env` file in this folder should contain the database password:

```
DB_PASSWORD=your_mysql_password
```

Git ignores `.env`, so the password stays out of the repo. The other settings
have defaults in `config.py`: `DB_HOST=localhost`, `DB_PORT=3306`,
`DB_USER=clinic_user`, `DB_NAME=clinic_system`.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/health` | 200 `{"service": "doctor", "status": "UP"}` | |
| GET | `/api/doctors` (optional `?specialty=Cardiology`) | 200 array of doctors | 503 `SERVICE_UNAVAILABLE` |
| GET | `/api/doctors/{doctor_id}` | 200 doctor | 404 `NOT_FOUND` |
| GET | `/api/doctors/{doctor_id}/slots` (optional `?date=2026-12-27`) | 200 array of available slots, sorted by date and time | 400 `VALIDATION_ERROR`, 404 `NOT_FOUND` |
| GET | `/api/slots/{slot_id}` | 200 slot, also when booked | 404 `NOT_FOUND` |
| PUT | `/api/slots/{slot_id}/reserve` | 200 slot with status `BOOKED` | 404 `NOT_FOUND`, 409 `SLOT_NOT_AVAILABLE` |
| PUT | `/api/slots/{slot_id}/release` | 200 slot with status `AVAILABLE` | 404 `NOT_FOUND`, 409 `INVALID_STATUS` |

Doctor fields: `doctor_id`, `name`, `specialty`, `consultation_fee`, `room`.
Slot fields: `slot_id`, `doctor_id`, `slot_date`, `start_time`, `status`.
Dates are `YYYY-MM-DD` and times are `HH:MM`.

## Notes

- SQL uses `%s` placeholders. Errors always use the standard
  `{"error": {"code", "message"}}` JSON format.
- `consultation_fee` is converted with `float()`. Dates use `isoformat()`.
  Times come back as `timedelta` and are converted to `HH:MM` with
  `(datetime.min + start_time).strftime("%H:%M")`.
- Reserve uses one UPDATE with `AND status = 'AVAILABLE'`, then checks
  `cursor.rowcount`. Release uses the same pattern in the other direction.
  Successful updates call `commit()`.

## Tests

Postman collection: `postman/doctor-service.postman_collection.json`
(21 requests in 5 folders). Run the folders in order with the Collection
Runner while MySQL is loaded. Folder 5 reserves slot 4 and releases it again
at the end, so the collection can be run again. The doctor and slot IDs in
the tests come from `database/sample_data.sql`.
