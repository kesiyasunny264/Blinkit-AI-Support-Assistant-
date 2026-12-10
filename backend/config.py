
import os
from pathlib import Path
from dotenv import load_dotenv

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# API configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")
# Gemini model
MODEL = os.getenv("MODEL", "gemini-3.1-flash-lite")

# Data file paths
PDF_PATH = BASE_DIR / "data" / "Blinkit Policy and FAQ.pdf"
DB_PATH = BASE_DIR / "data" / "blinkit.db"


def validate_configuration():

    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY is missing in .env")

    if not TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY is missing in .env")

    if not PDF_PATH.exists():
        raise FileNotFoundError(f"Policy PDF not found: {PDF_PATH}")

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    print("Configuration loaded successfully!")
    print("Model:", MODEL)
    print("Policy PDF: Found")
    print("Blinkit Database: Found")
