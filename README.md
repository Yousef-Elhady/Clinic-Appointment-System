# MediBook-31 Clinic Appointment System

Team 31 project for IS434 Service-Oriented Architecture, Faculty of Computers and Artificial Intelligence, Cairo University.

MediBook is a booking and billing system for a private clinic. Patients register, browse doctors, book a free time slot, see the price after the loyalty discount and insurance, get a confirmation message, and can cancel later. A doctor dashboard lists a day's appointments and marks them completed.

The system is one Java JSP web app (the user interface and API gateway) and five Python Flask services. The services talk to each other only through REST APIs with JSON.

## Team

- Belal Alaa El-Shabrawy, 20230096
- Mohammed Ismail, 20231135
- Yousef Elhady, 20230486
- Mohamed Yousry, 20230366
- Abdulrahman Alrashi, 20230768

Taken from the commit history.

- Database schema and sample data (`database/`): Mohammed Ismail
- Doctor & Schedule Service (`services/doctor/`): Mindlessdev
- Patient Service (`services/patient/`): Belal Alaa El-Shabrawy
- Billing Service (`services/billing/`): Mohammed Ismail, with the error handling standardised by Mindlessdev
- Appointment Service (`services/appointment/`): Mindlessdev (booking, cancel, complete, doctor dashboard query), Mohammed Ismail (F2 reschedule)
- Notification Service (`services/notification/`): Yousef Elhady, with Phase 3 fixes by Mohammed Ismail
- JSP pages and servlets (`webapp/`):
  - register, login, logout, AuthFilter, `book.jsp`, `myappointments.jsp`, `doctor.jsp`: Mohamed Yousry
  - doctors and slots pages, QuoteServlet, BookServlet, `confirmation.jsp`, MyAppointmentsServlet, CancelServlet, DoctorDashboardServlet: Yousef Elhady
- Postman collection, integration testing and QA (`postman/`, `docs/`): Abdulrahman Alrashi (Phase 1), Belal Alaa El-Shabrawy (Phases 2 and 3)

## Team parameters

- Clinic name: `MediBook-31`
- Team number T: `31`
- Booking fee: 20 + T = `51.00 EGP`, never covered by insurance
- Loyalty threshold: 3 + (T mod 3) = `4` completed visits
- Loyalty discount: `10%`

T is kept in one constant: `TEAM_NUMBER` in each service's `config.py`, and `team.number` in `webapp/src/main/resources/config.properties`.

## Architecture and ports

- Web app (JSP + Servlets on Apache Tomcat 10.x): port 8080
- Appointment Service: port 5001. Books, cancels and completes appointments by calling the other services.
- Doctor & Schedule Service: port 5002. Doctors and time slots.
- Billing Service: port 5003. Insurance plans, price quotes and invoices.
- Patient Service: port 5004. Registration, login, profile and visit count.
- Notification Service: port 5005. Builds the EMAIL and SMS, prints them to the console and logs them.
- MySQL 8.0: port 3306, database `clinic_system`

## Database approach

We use the official approach from the project document: `mysql-connector-python` with SQL written by hand. We do not use the Lab 08 tools (SQLAlchemy, Flask-Migrate, Flask-RESTful).

- Every query is parameterized (`cursor.execute(sql, params)`).
- All tables are in one database, `clinic_system`, but each table belongs to one service, and a service only runs SQL on its own tables:
  - Doctor & Schedule: `doctors`, `slots`
  - Patient: `patients`
  - Appointment: `appointments`
  - Billing: `insurance_plans`, `invoices`
  - Notification: `notification_log`
- A slot is reserved with one atomic statement (`UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'`, then the row count is checked), so two patients can never book the same slot.
- Passwords are stored with `werkzeug.security.generate_password_hash` and never returned.

## How to run

### 1. Database (MySQL 8.0)

```powershell
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

Then create the limited user the services connect with:

```sql
CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
```

Patients are not inserted with SQL. Create them through the register page or `POST /api/patients/register`, so their passwords are hashed.

`schema.sql` uses the MySQL 8 collation `utf8mb4_0900_ai_ci`. On XAMPP (MariaDB), replace it with `utf8mb4_unicode_ci` before loading.

### 2. Configuration

Create one file named `.env` in the repository root:

```
DB_PASSWORD=choose_a_password
```

Every `config.py` calls `load_dotenv()`, which looks in the service's folder and then in the folders above it, so this one file is read by all five services. Git ignores `.env`, so the password never reaches GitHub.

The other database settings have defaults in `config.py`: `DB_HOST=localhost`, `DB_PORT=3306`, `DB_USER=clinic_user`, `DB_NAME=clinic_system`. Add them to `.env` only if yours are different.

Service URLs also have defaults in each `config.py`, and they all use `127.0.0.1`. Do not change them to `localhost`: on Windows every call to `localhost` waits about 2 seconds for IPv6 first, so a Billing quote would take about 4 seconds and the Appointment Service, which gives up after 3, would fail every booking. With `127.0.0.1` a quote takes about 40 milliseconds.

### 3. The five services

One virtual environment is enough, because all services use the same libraries:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r services/patient/requirements.txt
```

Start each service in its own terminal, from the repository root:

```powershell
python services/doctor/app.py
python services/billing/app.py
python services/patient/app.py
python services/appointment/app.py
python services/notification/app.py
```

Check that each one answers `GET /health`, for example `http://127.0.0.1:5002/health` returns `{"service": "doctor", "status": "UP"}`.

### 4. Web app

```powershell
cd webapp
mvn package
```

Deploy `webapp/target/medibook.war` to Apache Tomcat 10.x and open `http://localhost:8080/medibook/login.jsp`. The service URLs and the team number are in `webapp/src/main/resources/config.properties`.

## Using the system

1. Register on `register.jsp` (insurance plan: none, BASIC, GOLD or STAFF), then log in.
2. Doctors page: filter by specialty, open a doctor's free slots.
3. Pick a slot. `book.jsp` shows the price breakdown from the Billing quote. Enter a reason and confirm.
4. `confirmation.jsp` shows the appointment number, doctor, room, date, time, total and whether the notification was sent. The EMAIL and SMS appear in the Notification Service console, and 2 rows are added to `notification_log`.
5. My appointments: cancel a CONFIRMED appointment. The slot becomes free and can be booked again, and the invoice is cancelled.
6. Doctor dashboard (F1): pick a doctor and a date, then mark an appointment completed. This adds a completed visit to the patient. From the 4th completed visit, the quote includes the 10% loyalty discount.
7. Stop any service: the others keep working, and anything that needs the stopped service answers with a JSON `503 SERVICE_UNAVAILABLE` error instead of crashing.

## APIs

Every error uses `{"error": {"code": "...", "message": "..."}}` with the matching HTTP status: 400 `VALIDATION_ERROR`, 401 `INVALID_CREDENTIALS`, 404 `NOT_FOUND`, 409 `SLOT_NOT_AVAILABLE` / `EMAIL_EXISTS` / `INVALID_STATUS`, 503 `SERVICE_UNAVAILABLE`. Every service has `GET /health`.

Doctor & Schedule (5002)
- `GET /api/doctors?specialty=ENT`
- `GET /api/doctors/{doctor_id}`
- `GET /api/doctors/{doctor_id}/slots?date=2026-12-27`
- `GET /api/slots/{slot_id}`
- `PUT /api/slots/{slot_id}/reserve`
- `PUT /api/slots/{slot_id}/release`

Patient (5004)
- `POST /api/patients/register`
- `POST /api/patients/login`
- `GET /api/patients/{patient_id}`
- `GET /api/patients/{patient_id}/appointments`
- `PUT /api/patients/{patient_id}/visits`

Billing (5003)
- `GET /api/billing/plans/{plan_code}`
- `POST /api/billing/quote`
- `POST /api/billing/invoices`
- `GET /api/billing/invoices/{appointment_id}`
- `PUT /api/billing/invoices/{appointment_id}/cancel`

Appointment (5001)
- `POST /api/appointments/book`
- `GET /api/appointments/{appointment_id}`
- `GET /api/appointments?patient_id=3`
- `GET /api/appointments?doctor_id=1&date=2026-12-27` (doctor dashboard, F1)
- `PUT /api/appointments/{appointment_id}/cancel`
- `PUT /api/appointments/{appointment_id}/complete`
- `PUT /api/appointments/{appointment_id}/reschedule` with `{"new_slot_id": 12}` (F2: another free slot of the same doctor; the invoice stays the same)

Notification (5005)
- `POST /api/notifications/send`
- `GET /api/notifications?patient_id=3`

## Tests

`postman/medibook-31.postman_collection.json` covers every endpoint above with its error cases. Import it into Postman and run the whole collection with all 5 services up. Folder 16 holds the service-down tests: stop one service, then run only its subfolder.

How to run it, what it checks and the latest results are in `docs/phase3-test-results.md`.

## Repository structure

- `database/`: `schema.sql` and `sample_data.sql`
- `services/`: one folder per Flask service, each with `app.py`, `config.py` and `requirements.txt`
- `webapp/`: the JSP/Servlet project (Maven)
- `postman/`: `medibook-31.postman_collection.json` (the full collection) and the per-service collections, including `appointment-reschedule` and `notification-service` for Phase 3
- `docs/`: integration checklists and test results
