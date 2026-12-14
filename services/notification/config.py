import os

import mysql.connector
from dotenv import load_dotenv


load_dotenv()

TEAM_NUMBER = 31
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
PORT = 5005

APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://127.0.0.1:5001").rstrip("/")
DOCTOR_SERVICE_URL = os.getenv("DOCTOR_SERVICE_URL", "http://127.0.0.1:5002").rstrip("/")
PATIENT_SERVICE_URL = os.getenv("PATIENT_SERVICE_URL", "http://127.0.0.1:5004").rstrip("/")
BILLING_SERVICE_URL = os.getenv("BILLING_SERVICE_URL", "http://127.0.0.1:5003").rstrip("/")

REQUEST_TIMEOUT = 3


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "clinic_user"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "clinic_system")
    )