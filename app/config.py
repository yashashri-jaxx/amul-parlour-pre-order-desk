import os
from pathlib import Path
from dotenv import load_dotenv


# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig")


# Get the JWT secret
JWT_SECRET = os.getenv("JWT_SECRET")

# Stop the application if the secret is missing
if not JWT_SECRET:
    raise RuntimeError(
        "JWT_SECRET is missing. Please add it to your .env file."
    )

if len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET must contain at least 32 characters."
    )


# Application configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./desk.db"
)

TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "30"))

LLM_MODE = os.getenv("LLM_MODE", "mock")

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")

NOTIFY_LOG = os.getenv("NOTIFY_LOG", "notifications.log")