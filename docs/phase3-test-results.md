# Phase 3 test results

MediBook-31. Tested by Member 6 (Belal Alaa El-Shabrawy, 20230096) on 17 December 2026, against `main` at commit b1d68c8. All five services were the team's real code from that commit.

## Setup

- Database: `database/schema.sql` and `database/sample_data.sql` loaded into a fresh database (MariaDB 10.4, with the collation changed as described in the README).
- Services: the five `app.py` files from `main`, started with `python app.py`.
- Billing was started with `DOCTOR_SERVICE_URL=http://127.0.0.1:5002` and `PATIENT_SERVICE_URL=http://127.0.0.1:5004`, the two `.env` lines from the README (see issue 1).
- Runner: newman 6.2.3, Postman's command-line runner, with `postman/medibook-31.postman_collection.json`.

## Results

All 5 services up (full output: `test-results/phase3-all-services-up.txt`)
- 175 requests in 16 folders, 621 assertions, 0 failed
- 8 assertions skipped: the F2 reschedule tests, because F2 is not on `main`

One service stopped at a time, running only that service's subfolder of folder 16 (outputs in `test-results/`)
- Doctor & Schedule down: 23 assertions, 0 failed
- Billing down: 22 assertions, 0 failed
- Patient down: 24 assertions, 0 failed
- Notification down: 10 assertions, 0 failed
- Appointment down: 10 assertions, 0 failed

The F2 tests were also run once against a temporary reschedule route that follows section 5.6 (not committed). All of them passed, so they will work when F2 is added.

## What was checked

Cancel (section 6.2)
- 200 with the appointment, status CANCELLED
- The slot is AVAILABLE again and the invoice is CANCELLED
- 2 CANCELLED rows in `notification_log` (one EMAIL, one SMS)
- Cancelling again, or completing a cancelled appointment: 409 INVALID_STATUS
- Unknown appointment: 404 NOT_FOUND
- The freed slot was booked again by another patient: 201, 600.00 + 51.00 = 651.00

Complete (section 6.3)
- 200 with status COMPLETED, and the patient's `completed_visits` went up by 1
- The invoice stays ISSUED, and 2 COMPLETED log rows were added
- Completing again, or cancelling a completed appointment: 409 INVALID_STATUS
- Unknown appointment: 404 NOT_FOUND

Loyalty unlocked by completing visits (T = 31, threshold 4)
- A patient with no insurance and 3 completed visits is quoted 400.00 + 51.00 = 451.00 for Dr. Salma Adel (no discount)
- After booking and completing a real appointment (4th visit), the same quote is 400.00 - 40.00 + 51.00 = 411.00

Doctor dashboard (F1)
- `GET /api/appointments?doctor_id=1&date=...` returns rows with `appointment_id`, `patient_name`, `slot_date`, `start_time`, `status`, `reason`, only for that date
- A day with no appointments gives an empty list
- Missing date, wrong date format, or non-numeric doctor_id: 400 VALIDATION_ERROR. Unknown doctor: 404 NOT_FOUND

Patient appointment history
- `GET /api/patients/{id}/appointments` returns the profile plus the appointments, newest first, with the right statuses and no `password_hash`
- A patient with no appointments gets an empty list. Unknown patient: 404 NOT_FOUND

One service down: every response is JSON, nothing crashes, and no HTML error page appears
- Doctor & Schedule down: book, quote, dashboard, cancel and send notification return 503 SERVICE_UNAVAILABLE. The cancel is rolled back, so the appointment stays CONFIRMED. Patient still answers.
- Billing down: book returns 503 and is undone, so the slot is AVAILABLE again, the appointment is CANCELLED and no invoice exists. Register with an insurance plan returns 503. Cancel returns 503, and the appointment stays CONFIRMED with its slot still BOOKED. A CONFIRMED notification returns 503. Doctor & Schedule still answers.
- Patient down: book returns 503 and the slot is not reserved. Quote, dashboard and send notification return 503. Complete returns 503 and the appointment stays CONFIRMED.
- Notification down: booking still succeeds (201, `"notification": "FAILED"`) and its invoice is ISSUED. Cancel still succeeds and frees the slot.
- Appointment down: patient history and send notification return 503. Billing quotes still work.

Data left in the database after all the runs
- Every CONFIRMED or COMPLETED appointment has an ISSUED invoice
- Every cancelled booking has a CANCELLED invoice, or no invoice when Billing was down during the booking
- No slot is BOOKED unless a CONFIRMED or COMPLETED appointment holds it

Team parameters (T = 31)
- `booking_fee` is 51.00 in every quote and invoice
- The discount starts at exactly 4 completed visits (3 visits: none, 4 visits: 10%)
- Every SMS and email subject says MediBook-31, and amounts are written like `171.00 EGP`
- `TEAM_NUMBER = 31` in all five `config.py` files and `team.number=31` in `config.properties`. The JSP pages take the clinic name from there. No other team's values (such as MediBook-7 or 27.00) appear anywhere.

Notification console output (from the Notification Service)

```
EMAIL TO: sara.<run id>@example.com
Subject: [MediBook-31] Appointment #1 confirmed
Body: Dear Sara, your appointment with Dr. Mona Khaled is on 2026-12-27 at 10:00, room A-101. Amount due: 171.00 EGP.
SMS TO: 01098765432 | MediBook-31: Appt #1 confirmed 2026-12-27 10:00. Pay 171.00 EGP.
```

Speed: a booking normally takes 0.4 to 0.7 seconds and a cancel about 0.3 seconds. During one full run a few calls took up to 2.7 seconds on this laptop, which is still under the 3-second timeout between services. Close heavy programs on the demo laptop.

## Issues found

### 1. Billing's service URLs still default to localhost (Member 1, blocker on Windows)

Not fixed since Phase 2. `services/billing/config.py` uses `http://localhost:5002` and `http://localhost:5004`. On Windows each call waits about 2 seconds for IPv6 first, so a quote takes about 4 seconds and the Appointment Service (3-second timeout) fails every booking with 503. Measured again on 17 December with the real Appointment Service: 3 bookings out of 3 failed.

It also leaves bad data. The rollback cancels the invoice, but that request reaches Billing before Billing has saved the invoice. All 3 failed bookings ended as a CANCELLED appointment with an ISSUED invoice.

Workaround already in the README: the two URL lines in `.env`. Proper fix: change the two defaults in `services/billing/config.py` to `http://127.0.0.1:5002` and `http://127.0.0.1:5004`. With either one, a quote takes about 40 milliseconds and all tests pass.

### 2. The Phase 3 servlets are missing (Member 5)

`myappointments.jsp` and `doctor.jsp` send requests to `/my-appointments`, `/cancel` and `/doctor-dashboard`, but MyAppointmentsServlet, CancelServlet and DoctorDashboardServlet are not on `main`, so those pages cannot work in the browser yet.

`myappointments.jsp` also shows `doctor_name`, `slot_date` and `start_time` for each row. Neither the Patient Service nor the Appointment Service returns these, so MyAppointmentsServlet has to look them up (Doctor & Schedule `GET /api/doctors/{doctor_id}` and `GET /api/slots/{slot_id}`).

### 3. F2 reschedule is not built (Member 3, optional bonus)

The Postman tests for it are ready and skip themselves until `PUT /api/appointments/{id}/reschedule` exists. If it is added, run folder 15 again and update the README.

### 4. `postman/notification-service.postman_collection.json` is empty (Member 3, low)

The file has 0 bytes, so Postman cannot import it. Commit the real collection or delete the file. All Notification requests are already in `medibook-31.postman_collection.json`.

### 5. Dashboard rows are not sorted by time (Member 2, low)

The dashboard query returns the newest appointment first. Sorting by `start_time` would read better for a doctor's day.

## Before the final demo

- [ ] `.env` in the repository root with `DB_PASSWORD` and the two Billing URL lines (README, step 2)
- [ ] Fresh database: drop `clinic_system`, then load `schema.sql` and `sample_data.sql`, and create `clinic_user`
- [ ] All 5 services and Tomcat running, and every `/health` answers
- [ ] Postman: run the whole collection, 0 failed (screenshot of the Runner summary)
- [ ] Stop each service in turn and run its subfolder of folder 16 (screenshots)
- [ ] Browser: register, log in, book, confirmation, my appointments, cancel, book the same slot again, doctor dashboard, mark completed (screenshots)
- [ ] Notification console with the EMAIL and SMS, and MySQL with the invoice and the 2 `notification_log` rows (screenshots)
- [ ] Reload the database once more right before the demo, so all sample slots are free

## Submission

GitHub (public): https://github.com/Yousef-Elhady/Clinic-Appointment-System

ZIP, after everything is merged into `main`:

```
git checkout main
git pull
git archive --format=zip --prefix=medibook-31/ -o medibook-31-phase3.zip HEAD
```
