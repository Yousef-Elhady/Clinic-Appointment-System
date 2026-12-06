# Patient Service (port 5004)

Owner: Member 3 (Belal Alaa El-Shabrawy, 20230096)

Manages patient accounts, login and visit history. It owns only the `patients` table.
It calls the Billing Service to check insurance plans and, in Phase 3, the Appointment
Service to list a patient's appointments.

## Run

```
cd services/patient
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Database settings come from a `.env` file in this folder, which git ignores. Create it with at least
`DB_PASSWORD=your_mysql_password`. `DB_HOST`, `DB_PORT`, `DB_USER` and `DB_NAME` default to
`localhost`, `3306`, `clinic_user` and `clinic_system`.

MySQL must have `database/schema.sql` loaded. Billing (5003) must be running to register with an
insurance plan; registering without one works even when Billing is down.

## Endpoints

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/health` | 200 `{"service": "patient", "status": "UP"}` | |
| POST | `/api/patients/register` | 201 + profile | 400 `VALIDATION_ERROR`, 409 `EMAIL_EXISTS`, 503 `SERVICE_UNAVAILABLE` |
| POST | `/api/patients/login` | 200 `{"patient_id": 3, "name": "..."}` | 400 `VALIDATION_ERROR`, 401 `INVALID_CREDENTIALS` |
| GET | `/api/patients/{patient_id}` | 200 profile | 404 `NOT_FOUND` |
| PUT | `/api/patients/{patient_id}/visits` | 200 profile with `completed_visits` + 1 | 404 `NOT_FOUND` |
| GET | `/api/patients/{patient_id}/appointments` (Phase 3) | 200 profile + `appointments` list | 404 `NOT_FOUND`, 503 `SERVICE_UNAVAILABLE` |

Profile JSON (never includes the password or its hash):

```json
{"patient_id": 3, "name": "Sara Mahmoud", "email": "sara@example.com", "phone": "01098765432",
 "insurance_plan_code": "GOLD", "completed_visits": 0}
```

Register body: `name`, `email`, `phone`, `password`, `insurance_plan_code` (optional; missing,
`null` or `""` means no insurance).

## Rules it follows

- Validation on register: name not empty, email contains `@`, phone is 11 digits starting with
  `01`, password at least 6 characters. All problems are reported together in one message.
- The plan is checked with Billing `GET /api/billing/plans/{plan_code}` (`timeout=3`). Billing 404
  means 400 for the patient; Billing down means 503. The plan is saved with Billing's official code.
- Passwords are stored with `werkzeug.security.generate_password_hash` and checked with
  `check_password_hash`.
- Email is saved in lower case. A duplicate email is caught by the table's UNIQUE key on INSERT,
  so two simultaneous registrations cannot both succeed. That case returns 409 `EMAIL_EXISTS`.
- Login gives the same 401 for an unknown email and a wrong password, so it does not reveal which
  emails have accounts.
- `visits` adds 1 in one statement (`SET completed_visits = completed_visits + 1`) and uses
  `rowcount` to detect an unknown patient.
- Parameterized SQL only. Every error, including unknown URLs, wrong methods and a database that
  is down, returns the standard `{"error": {"code", "message"}}` JSON, never an HTML page.

## Tests

`postman/patient-service.postman_collection.json`: 31 requests. Run folders 1 to 8 with the
Collection Runner. They can be run again and again, because every run registers new emails. Folder 2
creates the 3 fixed test patients (no insurance, BASIC, GOLD; password `Secret123`). Folder 9 is a
manual test: stop Billing first.
