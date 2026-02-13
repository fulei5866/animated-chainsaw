"""
Configuration settings for the Financial Service System.
"""

import os
from typing import Dict, Any

# Application Settings
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
TIMEZONE = os.getenv("TIMEZONE", "UTC")

# Database Configuration
DATABASE_CONFIG: Dict[str, Any] = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "database": os.getenv("DB_NAME", "financial_db"),
    "user": os.getenv("DB_USER", "admin"),
    "password": os.getenv("DB_PASSWORD", ""),
    "pool_size": int(os.getenv("DB_POOL_SIZE", "10")),
}

# MongoDB Configuration
MONGODB_CONFIG: Dict[str, Any] = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "database": os.getenv("MONGO_DB", "financial_big_data"),
    "username": os.getenv("MONGO_USER", ""),
    "password": os.getenv("MONGO_PASSWORD", ""),
}

# Redis Configuration
REDIS_CONFIG: Dict[str, Any] = {
    "host": os.getenv("REDIS_HOST", "localhost"),
    "port": int(os.getenv("REDIS_PORT", "6379")),
    "db": int(os.getenv("REDIS_DB", "0")),
    "password": os.getenv("REDIS_PASSWORD", ""),
}

# API Keys
API_KEYS: Dict[str, str] = {
    "stock_api": os.getenv("STOCK_API_KEY", ""),
    "currency_api": os.getenv("CURRENCY_API_KEY", ""),
    "news_api": os.getenv("NEWS_API_KEY", ""),
}

# Stock Analysis Settings
STOCK_ANALYSIS_CONFIG: Dict[str, Any] = {
    "default_period": "1y",
    "default_interval": "1d",
    "cache_duration": 3600,  # seconds
    "max_retries": 3,
}

# Currency Settings
CURRENCY_CONFIG: Dict[str, Any] = {
    "base_currency": "USD",
    "update_frequency": 3600,  # seconds
    "supported_currencies": ["USD", "EUR", "GBP", "JPY", "CNY", "AUD", "CAD", "CHF"],
}

# Accounting Settings
ACCOUNTING_CONFIG: Dict[str, Any] = {
    "fiscal_year_start": "01-01",
    "default_currency": "USD",
    "decimal_places": 2,
    "multi_currency_enabled": True,
}

# R&D Expense Settings
RD_EXPENSE_CONFIG: Dict[str, Any] = {
    "expense_categories": [
        "Personnel",
        "Equipment",
        "Materials",
        "Software",
        "Consulting",
        "Travel",
        "Other"
    ],
    "approval_threshold": 10000.0,
}

# Report Settings
REPORT_CONFIG: Dict[str, Any] = {
    "output_directory": os.getenv("REPORT_DIR", "./reports"),
    "formats": ["pdf", "excel", "csv"],
    "logo_path": os.getenv("LOGO_PATH", ""),
}

# Notification Settings
NOTIFICATION_CONFIG: Dict[str, Any] = {
    "email_enabled": os.getenv("EMAIL_ENABLED", "False").lower() == "true",
    "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
    "smtp_port": int(os.getenv("SMTP_PORT", "587")),
    "smtp_user": os.getenv("SMTP_USER", ""),
    "smtp_password": os.getenv("SMTP_PASSWORD", ""),
    "from_email": os.getenv("FROM_EMAIL", "noreply@example.com"),
}

# Security Settings
SECURITY_CONFIG: Dict[str, Any] = {
    "secret_key": os.getenv("SECRET_KEY", "change-this-secret-key"),
    "token_expiration": 3600,  # seconds
    "password_min_length": 8,
    "require_https": os.getenv("REQUIRE_HTTPS", "False").lower() == "true",
}

# Logging Settings
LOGGING_CONFIG: Dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "level": LOG_LEVEL,
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": "financial_service.log",
            "formatter": "default",
            "level": LOG_LEVEL,
        },
    },
    "root": {
        "level": LOG_LEVEL,
        "handlers": ["console", "file"],
    },
}
