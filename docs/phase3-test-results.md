# Phase 3 test results

MediBook-31. Tested by Member 6 (Belal Alaa El-Shabrawy, 20230096) on 18 December 2026, against `main` at commit 44f8a73. That commit has all Phase 3 work: the servlets (Member 5) and F2 reschedule (Member 3). All five services were the team's real code from that commit. An earlier round on 17 December, at commit b1d68c8, found issues 2 to 4 below, which are now fixed.

## Setup

- Database: `database/schema.sql` and `database/sample_data.sql` loaded into a fresh database (MariaDB 10.4, with the collation changed as described in the README).
- Services: the five `app.py` files from `main`, started with `python app.py`.
- The full run used the service URLs from each `config.py`, with nothing overridden, after the Billing fix (fixed issue 1 below). The service-down runs and the team collections ran just before that fix, with Billing given the same two `127.0.0.1` URLs through the environment.
- Runner: newman 6.2.3, Postman's command-line runner, with `postman/medibook-31.postman_collection.json`.

## Results

All 5 services up (full output: `test-results/phase3-all-services-up.txt`)
- 175 requests in 16 folders, 630 assertions, 0 failed, 0 skipped. newman's own counter says 180 requests, because it also counts a few lookups that the tests make.
- The F2 reschedule tests in folder 15 now run against the real route, and all of them pass.

One service stopped at a time, running only that service's subfolder of folder 16 (outputs in `test-results/`)
- Doctor & Schedule down: 23 assertions, 0 failed
- Billing down: 22 assertions, 0 failed
- Patient down: 24 assertions, 0 failed
- Notification down: 10 assertions, 0 failed
- Appointment down: 10 assertions, 0 failed

The team's own Phase 3 collections, each on a freshly loaded database (outputs in `test-results/phase3-team-*.txt`)
- `appointment-reschedule.postman_collection.json`: 30 requests, 89 assertions, 0 failed
- `notification-service.postman_collection.json`: 25 requests, 79 assertions, 0 failed
- `appointment-phase3.postman_collection.json`: 17 requests, 17 assertions, 0 failed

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

F2 reschedule (section 5.6)
- `PUT /api/appointments/{id}/reschedule` with `{"new_slot_id": ...}` returns 200 with the appointment, `old_slot_id`, the new `slot` and `notification`
- The appointment keeps its number and stays CONFIRMED, the old slot is AVAILABLE again and the new slot is BOOKED
- The invoice does not change (still ISSUED, 651.00)
- 2 RESCHEDULED rows in `notification_log`
- Missing `new_slot_id`, or a slot of another doctor: 400 VALIDATION_ERROR. New slot already booked: 409 SLOT_NOT_AVAILABLE. COMPLETED appointment: 409 INVALID_STATUS. Unknown appointment: 404 NOT_FOUND
- Checked by hand with each service stopped: Doctor & Schedule down gives 503 and the appointment does not move. With Billing, Patient or Notification down the reschedule still works, because it does not need Billing, and a failed notification only shows `"notification": "FAILED"`, as in booking.

One service down: every response is JSON, nothing crashes, and no HTML error page appears
- Doctor & Schedule down: book, quote, dashboard, cancel, reschedule and send notification return 503 SERVICE_UNAVAILABLE. The cancel is rolled back, so the appointment stays CONFIRMED. Patient still answers.
- Billing down: book returns 503 and is undone, so the slot is AVAILABLE again, the appointment is CANCELLED and no invoice exists. Register with an insurance plan returns 503. Cancel returns 503, and the appointment stays CONFIRMED with its slot still BOOKED. A CONFIRMED notification returns 503. Doctor & Schedule still answers.
- Patient down: book returns 503 and the slot is not reserved. Quote, dashboard and send notification return 503. Complete returns 503 and the appointment stays CONFIRMED.
- Notification down: booking still succeeds (201, `"notification": "FAILED"`) and its invoice is ISSUED. Cancel still succeeds and frees the slot.
- Appointment down: patient history and send notification return 503. Billing quotes still work.

Data left in the database after all the runs, including the reschedules
- Every CONFIRMED or COMPLETED appointment has an ISSUED invoice
- No CANCELLED appointment has an ISSUED invoice. Each one has a CANCELLED invoice, or no invoice when Billing was down during the booking
- Every BOOKED slot is held by exactly one CONFIRMED or COMPLETED appointment, and no AVAILABLE slot is held by one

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

Web app (checked by reading the code, not run: there is no Maven or Tomcat on the test laptop)
- Every visible link and form on the JSP pages now has a servlet, including the Phase 3 ones: `/my-appointments`, `/cancel` and `/doctor-dashboard` (GET shows the day, POST marks completed).
- MyAppointmentsServlet looks up the doctor name, date and time for each row, which the issue 2 notes from 17 December asked for.
- The Reschedule button on `myappointments.jsp` stays hidden, because nothing sets `rescheduleEnabled` and there is no `/reschedule` servlet. F2 works through the API, so show it in Postman (folder 15) during the demo.

Speed (18 December run): a booking took 0.7 to 1.4 seconds, cancel 0.56, complete 0.26 to 0.49 and reschedule 0.39 seconds. All are under the 3-second timeout between services, but close heavy programs on the demo laptop.

## Issues found

### Open: dashboard rows are not sorted by time (Member 2, low)

The dashboard query still returns the newest appointment first (`ORDER BY appointment_id DESC`). Sorting by `start_time` would read better for a doctor's day.

### Action needed: change the `clinic_user` password (Member 3)

Commit 66d648e added `services.zip` (27 MB) to the repository root. Inside were 1,893 files of a Billing `venv`, part of a `.git` folder, and `services/billing/.env` with a real `DB_PASSWORD` for `clinic_user`. Git ignores `.env` and `venv/`, but not a zip that contains them. The file is now deleted (see below), but it stays in the Git history of a public repository, so change that password on the machine that used it.

### Fixed on 18 December, by Member 6

1. Billing's service URLs defaulted to localhost. `services/billing/config.py` used `http://localhost:5002` and `http://localhost:5004`. On Windows each call waited about 2 seconds for IPv6 first, so a quote took 4.2 to 4.4 seconds and the Appointment Service (3-second timeout) failed every booking with 503. The failed bookings also left bad data: the rollback cancels the invoice before Billing has saved it, so each one ended as a CANCELLED appointment with an ISSUED invoice. The defaults are now `http://127.0.0.1:5002` and `http://127.0.0.1:5004`, the same as in the other four services. A quote now takes 47 to 112 milliseconds, the full collection passes (630 of 630) with no URLs set in `.env`, and no CANCELLED appointment has an ISSUED invoice.
2. `services.zip` was deleted from the repository, and `*.zip` was added to `.gitignore` so no archive, including `medibook-31-phase3.zip` itself, is committed by mistake. The services in it were not needed, because they are all in `services/`.

### Fixed by the team since 17 December

- The Phase 3 servlets were missing. MyAppointmentsServlet, CancelServlet and DoctorDashboardServlet were added in 640db92.
- F2 reschedule was not built. It was added in 66d648e and passes every test.
- `postman/notification-service.postman_collection.json` was empty. It now has 25 requests, and all pass.

## Before the final demo

- [ ] `.env` in the repository root with `DB_PASSWORD` (README, step 2)
- [ ] Fresh database: drop `clinic_system`, then load `schema.sql` and `sample_data.sql`, and create `clinic_user`
- [ ] All 5 services and Tomcat running, and every `/health` answers
- [ ] Postman: run the whole collection, 0 failed (screenshot of the Runner summary)
- [ ] Stop each service in turn and run its subfolder of folder 16 (screenshots)
- [ ] Browser: register, log in, book, confirmation, my appointments, cancel, book the same slot again, doctor dashboard, mark completed (screenshots)
- [ ] Postman: reschedule an appointment (folder 15), then show the old slot free and the new one booked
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
