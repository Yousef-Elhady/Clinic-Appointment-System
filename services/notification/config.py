import os

import mysql.connector
from dotenv import load_dotenv


load_dotenv()

TEAM_NUMBER = 31
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
PORT = 5005

APPOINTMENT_URL = os.getenv("APPOINTMENT_URL", "http://localhost:5001")
PATIENT_URL = os.getenv("PATIENT_URL", "http://localhost:5004")
DOCTOR_URL = os.getenv("DOCTOR_URL", "http://localhost:5002")
BILLING_URL = os.getenv("BILLING_URL", "http://localhost:5003")

TIMEOUT = 3


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "clinic_user"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "clinic_system")
    )