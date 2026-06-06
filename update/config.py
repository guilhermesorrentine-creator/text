import os
    # pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

class Config:
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    DATABASE_NAME = os.environ.get("DATABASE_NAME", "textstock")
    SECRET_KEY = os.environ.get("SECRET_KEY", "super-secret-key-change-in-prod")
    
    # Adicionando configurações do SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///estoque.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

config = Config()
