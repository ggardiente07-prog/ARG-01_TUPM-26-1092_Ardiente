import os


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-placeholder-change-in-env")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///agr01_users.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False