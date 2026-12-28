import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / '.env')
class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-replace-me')
    MONGO_URI = os.getenv('MONGO_URI','')
    DATABASE_NAME = os.getenv('DATABASE_NAME','gayatri_mobile_analytics')
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024
    UPLOAD_FOLDER = str(Path(__file__).resolve().parent / 'uploads' / 'datasets')
    REPORT_FOLDER = str(Path(__file__).resolve().parent / 'reports')
