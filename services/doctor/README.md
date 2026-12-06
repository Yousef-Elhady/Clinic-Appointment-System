# Doctor Service

Hi, this is my part in MediBook (Member 2). My service runs on port 5002. It shows
the doctors and their free appointment slots, and it can reserve a slot or make
it free again.

I only use the `doctors` and `slots` tables. I don't call the other services.

## How to run it

First, MySQL has to be running, and I loaded `database/schema.sql` and
`database/sample_data.sql` in it.

I also made a `.env` file in this folder and put my database password in it:

```
DB_PASSWORD=my_password
```

Git ignores the `.env` file, so my password is not in the repo. The other
database settings already have defaults in my `config.py`, so I only needed
the password.

Then I run it like this:

```
cd services/doctor
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## My endpoints

- `GET /health` — returns `{"service": "doctor", "status": "UP"}`
- `GET /api/doctors` — all doctors. I can also filter by specialty, for example `?specialty=Cardiology`
- `GET /api/doctors/{doctor_id}` — one doctor, or 404 if it does not exist
- `GET /api/doctors/{doctor_id}/slots` — the free slots of one doctor, sorted by date and time. I can also add `?date=2026-12-27` to see only one day. If the date format is wrong I return 400
- `GET /api/slots/{slot_id}` — one slot. This also works if the slot is already booked
- `PUT /api/slots/{slot_id}/reserve` — changes a free slot to `BOOKED`
- `PUT /api/slots/{slot_id}/release` — changes a `BOOKED` slot back to `AVAILABLE`

A doctor looks like this: `{"doctor_id", "name", "specialty", "consultation_fee", "room"}`
and a slot looks like this: `{"slot_id", "doctor_id", "slot_date", "start_time", "status"}`.
My dates are `YYYY-MM-DD` and my times are `HH:MM`.

For errors I always return the same JSON, for example
`{"error": {"code": "NOT_FOUND", "message": "Doctor 99 not found"}}`, even for a
wrong URL. I never return an HTML error page.

## Two things I was careful about

**Reserving a slot:** I don't first do a SELECT to check if the slot is free and
then UPDATE it, because two people could book the same slot at the same time.
Instead I use one UPDATE with `AND status = 'AVAILABLE'` in it, and then I check
`cursor.rowcount` (how many rows changed). If it is 1, the reserve worked and I
commit it. If it is 0, the slot does not exist (404) or it is already booked
(409). Release does the same thing in the other direction.

**MySQL data types:** MySQL gives me the fee as a `Decimal`, the date as a date
object, and the time as a `timedelta`, and Flask cannot send those in JSON. So I
convert the fee with `float()`, the date with `isoformat()`, and the time with
`(datetime.min + start_time).strftime("%H:%M")`.

## Tests

I made a Postman collection in `postman/doctor-service.postman_collection.json`
with 21 requests in 5 folders. I run the folders in order. Folder 5 reserves
slot 4 and releases it again at the end, so I can run it again. The slot and
doctor IDs I use in the tests come from `database/sample_data.sql`.
