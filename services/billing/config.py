import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

TEAM_NUMBER = 31
PORT = int(os.getenv("PORT", 5003))

CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_PERCENT = 10

DOCTOR_SERVICE_URL = os.getenv(
    "DOCTOR_SERVICE_URL", "http://localhost:5002"
).rstrip("/")

PATIENT_SERVICE_URL = os.getenv(
    "PATIENT_SERVICE_URL", "http://localhost:5004"
).rstrip("/")

REQUEST_TIMEOUT = 3


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "clinic_user"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "clinic_system"),
    )
