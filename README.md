# MediBook Clinic Appointment System

Team 31 project for IS434.

## Team parameters

- Clinic name: `MediBook-31`
- Team number: `31`
- Booking fee: `51.00 EGP`
- Loyalty threshold: `3 + (31 mod 3) = 4` completed visits
- Loyalty discount: `10%`

## Repository structure

- `database/`: MySQL schema and sample data
- `services/doctor/`: Doctor and Schedule Service on port 5002
- `services/patient/`: Patient Service on port 5004
- `services/billing/`: Billing Service on port 5003
- `services/appointment/`: Appointment skeleton on port 5001
- `services/notification/`: Notification skeleton on port 5005
- `webapp/`: Java JSP/Servlet API gateway on Tomcat port 8080
- `postman/`: Phase 1 and service Postman collections

## Run the Phase 1 services

Create MySQL database and load the schema and sample data:

```powershell
mysql -u root -p < database/schema.sql
mysql -u root -p clinic_system < database/sample_data.sql
```

Configure `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in each service environment or `.env` file.

Start each service:

```powershell
python services/doctor/app.py
python services/billing/app.py
python services/patient/app.py
python services/appointment/app.py
python services/notification/app.py
```

Build and package the JSP application:

```powershell
cd webapp
mvn package
```

Deploy `webapp/target/medibook.war` to Apache Tomcat 10.x and open `http://localhost:8080/medibook/login.jsp`.