
"""
Configuration settings for AgriAdvisor Backend
"""

import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent.parent
load_dotenv(ROOT_DIR / ".env")


def build_mysql_uri():
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "agriadvisor")

    return (
        f"mysql+pymysql://{quote_plus(user)}:"
        f"{quote_plus(password)}@{host}:{port}/{database}"
        "?charset=utf8mb4"
    )


class Config:
    """Base configuration"""

    SECRET_KEY = os.getenv("SECRET_KEY", "")
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    # MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "agriadvisor")

    SQLALCHEMY_DATABASE_URI = build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = DEBUG

    # JWT
    JWT_SECRET = os.getenv("JWT_SECRET", "")
    JWT_EXPIRATION_HOURS = int(
        os.getenv("JWT_EXPIRATION_HOURS", "24")
    )

    # SMTP
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_EMAIL = os.getenv(
        "SMTP_EMAIL", "agriadvisor55@gmail.com"
    )
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

    # Google OAuth
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")

    # OTP
    OTP_EXPIRATION_MINUTES = 10
    OTP_MAX_ATTEMPTS = 3

    # API Keys
    DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "")
    WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")

    # File Upload
    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER", str(BASE_DIR / "uploads")
    )
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

    # Pagination
    ITEMS_PER_PAGE = 20

    # CORS
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5000"
        ).split(",")
        if origin.strip()
    ]

    @classmethod
    def validate(cls):
        required = {
            "SECRET_KEY": cls.SECRET_KEY,
            "JWT_SECRET": cls.JWT_SECRET,
            "SMTP_EMAIL": cls.SMTP_EMAIL,
            "SMTP_PASSWORD": cls.SMTP_PASSWORD,
        }

        for name, value in required.items():
            if not value:
                raise ValueError(
                    f"Missing required environment variable: {name}"
                )

        if len(cls.SECRET_KEY) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")

        if len(cls.JWT_SECRET) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False

    @classmethod
    def validate(cls):
        super().validate()

        if not cls.CORS_ORIGINS:
            raise ValueError("CORS_ORIGINS must be configured")

        if "*" in cls.CORS_ORIGINS:
            raise ValueError("Wildcard CORS is not allowed in production")


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
