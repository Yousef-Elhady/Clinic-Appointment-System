# Phase 2 integration checklist

MediBook-31. Checked by Member 6 (Belal Alaa El-Shabrawy, 20230096) on 14 December 2026, against `main` at commit 71ca0b6.

## How to run the tests

1. Load the database: `database/schema.sql`, then `database/sample_data.sql`.
2. Start all 5 services (`python app.py` in each folder under `services/`).
3. In Postman, import `postman/medibook-31.postman_collection.json` and click Run collection. Keep the default order, because later requests use IDs saved by earlier ones.
   From a terminal instead: `npx newman run postman/medibook-31.postman_collection.json`
4. Each run registers 4 new patients and books one slot of doctor 1 and one of doctor 2. Each doctor has 4 sample slots, so after 4 runs drop the database and load the two SQL files again.

The collection has 104 requests in 10 folders. Every response is checked to be JSON, and every error is checked to use the `{"error": {"code", "message"}}` body.

- 01 Health checks: `/health` on all 5 services
- 02 Doctor & Schedule: the Phase 1 endpoints and their errors; saves the slots that the booking tests use
- 03 Patient: registers Ahmed (no insurance), Youssef (BASIC), Sara (GOLD) and Mariam (GOLD, loyalty test); login, profile, visits and their errors
- 04 Billing - insurance plans
- 05 Billing - quote: exact numbers for no insurance, BASIC, BASIC at the cap, GOLD, and both sides of the loyalty threshold
- 06 Billing - invoices: create, duplicate (409), read, cancel, cancel again (409), not found
- 07 Appointment - book: every step of section 6.1, the full booking response, the slot is BOOKED afterwards, the invoice exists, the same slot again (409)
- 08 Appointment - read: one appointment, a patient's list newest first, errors
- 09 Notification: 2 log rows per send, message content, CONFIRMED, CANCELLED and COMPLETED, errors
- 10 JSON errors on every service: unknown endpoint (404) and wrong method (405)

## Expected prices (T = 31)

Booking fee 20 + 31 = 51.00 EGP. Loyalty threshold 3 + (31 mod 3) = 4 completed visits.

- No insurance, Dr. Mona Khaled: 600.00 - 0.00 + 51.00 = 651.00
- BASIC, Dr. Hany Fawzy: 350.00 - 175.00 + 51.00 = 226.00
- BASIC, Dr. Mona Khaled: 50% is 300.00 but the cap is 200.00, so 600.00 - 200.00 + 51.00 = 451.00
- GOLD, Dr. Mona Khaled: 600.00 - 480.00 + 51.00 = 171.00
- GOLD, Dr. Hany Fawzy: 350.00 - 280.00 + 51.00 = 121.00
- GOLD with 3 completed visits: no discount, 171.00
- GOLD with 4 completed visits: 600.00 - 60.00 = 540.00, 80% of that is 432.00, so 540.00 - 432.00 + 51.00 = 159.00

## Configuration

- [x] Ports are Appointment 5001, Doctor & Schedule 5002, Billing 5003, Patient 5004 and Notification 5005, the same in every `config.py` and in `webapp/src/main/resources/config.properties`
- [x] T = 31 in all five `config.py` files and in `config.properties`
- [x] Booking fee and loyalty threshold are computed from T in `services/billing/config.py`
- [x] Calls between services use `timeout=3` (Billing and Patient)
- [x] No `.env`, `venv` or `webapp/target` is committed
- [ ] Billing's service URLs default to `localhost` (issue 1)

## Ground rules

- [x] `/health` returns `{"service": ..., "status": "UP"}` on all 5 services
- [x] Unknown endpoints return 404 JSON and wrong methods return 405 JSON on all 5 services
- [x] Every Doctor, Patient and Billing error case returns the right status and error code
- [x] Money is a number with 2 decimals in quotes and invoices
- [x] `password_hash` never appears in a response

## Phase 2 status on main

- [x] Billing (Member 1): plans, quote, invoices, get invoice and cancel invoice. All Billing tests pass.
- [ ] Appointment (Member 2): only `/health` is on main. book, GET one appointment and GET a patient's appointments are missing.
- [ ] Notification (Member 3): only `/health` is on main. send and history are missing.
- [ ] JSP (Members 4 and 5): `book.jsp`, `confirmation.jsp`, `QuoteServlet` and `BookServlet` are missing.

## What the Appointment and Notification tests expect

All of this comes from sections 5.4, 5.5 and 6.1 of the project document.

`POST /api/appointments/book`
- 201 with the booking response from section 5.4: `appointment_id`, `status`, `doctor` {`doctor_id`, `name`, `room`}, `slot` {`slot_id`, `slot_date`, `start_time`}, `invoice` {`total`, `insurance_covered`, `booking_fee`} and `notification`
- 400 VALIDATION_ERROR if a field is missing, an ID is not a positive integer, the body is not JSON, or the slot belongs to another doctor
- 404 NOT_FOUND for an unknown patient or slot, and the slot stays AVAILABLE
- 409 SLOT_NOT_AVAILABLE when the slot is already booked

`GET /api/appointments/{appointment_id}`
- 200 with `appointment_id`, `patient_id`, `doctor_id`, `slot_id`, `reason` and `status`
- 404 NOT_FOUND for an unknown ID

`GET /api/appointments?patient_id={id}`
- 200 with that patient's appointments, newest first, as a JSON array (`{"appointments": [...]}` also works); an empty list if there are none
- 400 VALIDATION_ERROR if `patient_id` is missing or not a number

`POST /api/notifications/send`
- 201 with `{"logged": 2}`
- 400 VALIDATION_ERROR for an unknown type, a missing field or a body that is not JSON
- 404 NOT_FOUND for an unknown appointment

`GET /api/notifications?patient_id={id}`
- 200 with that patient's `notification_log` rows, newest first, as a JSON array (`{"notifications": [...]}` also works). Each row uses the column names: `notification_id`, `appointment_id`, `patient_id`, `channel`, `type`, `message`, `sent_at`
- 400 VALIDATION_ERROR if `patient_id` is missing or not a number

Message content
- The SMS contains `MediBook-31`, `#` followed by the appointment ID, the slot date and time, and the amount written as `171.00 EGP`
- The EMAIL contains the patient's first name, the doctor's name, the room, the date, the time and the amount written as `171.00 EGP`
- CANCELLED and COMPLETED messages say "cancelled" and "completed"

## Issues found

### 1. Every booking fails on Windows because Billing takes 4 seconds (Member 1, blocker)

`services/billing/config.py` defaults `DOCTOR_SERVICE_URL` and `PATIENT_SERVICE_URL` to `http://localhost:...`. On Windows, `localhost` is tried as IPv6 (`::1`) first. Flask only listens on IPv4, so every call waits about 2 seconds before it falls back to `127.0.0.1`.

Measured: `POST /api/billing/quote` took 4.10 to 4.26 seconds and `POST /api/billing/invoices` took 4.18 seconds. The Appointment Service waits at most 3 seconds for Billing, so every booking ends in 503. With this config the collection's booking tests fail (32 failed assertions). With `127.0.0.1` they all pass.

Fix: change the two defaults to `http://127.0.0.1:5002` and `http://127.0.0.1:5004`. The Patient Service already does this. Members 2 and 3 should use `127.0.0.1` in their `config.py` too.

### 2. A slow Billing call can leave an invoice on a cancelled appointment (Member 2, Phase 3)

When the invoice call times out, the Appointment Service releases the slot and cancels the appointment (step 6 of section 6.1). Billing does not know that, so it finishes its work and saves the invoice a second later. Seen in testing: appointment 1 was CANCELLED and the invoice for appointment 1 was ISSUED.

Fix: in the compensation step, also call `PUT /api/billing/invoices/{appointment_id}/cancel` and ignore a 404.

### 3. Appointment, Notification and the Phase 2 JSP pages are not on main (Members 2, 3, 4 and 5)

The Phase 2 deadline is Monday 14 December, 11:59 PM. Push and merge before then, so the whole collection can be run once on one laptop before submitting.

### 4. `schema.sql` only works on MySQL 8 (database owner, low)

The collation `utf8mb4_0900_ai_ci` does not exist in MariaDB (XAMPP) or MySQL 5.7, so the script fails there. It works on MySQL 8.0, which the project requires. If the demo laptop uses XAMPP, change it to `utf8mb4_unicode_ci`.

## Before submitting

- [ ] All 5 services and Tomcat run on one laptop with the real database
- [ ] Postman Runner shows 0 failed tests (screenshot)
- [ ] `book.jsp` shows the price breakdown, and `confirmation.jsp` shows the appointment number, doctor, room, date, time, total and notification status (screenshots)
- [ ] The Notification console shows the EMAIL and the SMS (screenshot)
- [ ] MySQL shows the invoice and the 2 log rows for the booking (screenshot):
  `SELECT * FROM invoices WHERE appointment_id = N;`
  `SELECT * FROM notification_log WHERE appointment_id = N;`
- [ ] Every member has commits on GitHub and the repository is public

## Submission

GitHub: https://github.com/Yousef-Elhady/Clinic-Appointment-System

ZIP, after everything is merged into main:

```
git checkout main
git pull
git archive --format=zip --prefix=medibook-31/ -o medibook-31-phase2.zip HEAD
```

`git archive` packs exactly what is committed, so `venv`, `.env` and `webapp/target` are left out. The files sit inside a `medibook-31/` folder, as section 9 asks.
