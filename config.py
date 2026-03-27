import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key'
    

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///ExactMatch.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # API Keys
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'gemini-api-key')
    HH_EMPLOYER_ID = os.environ.get('HH_EMPLOYER_ID', ' ')

    HH_CLIENT_ID=os.environ.get('HH_CLIENT_ID', '')
    HH_CLIENT_SECRET=os.environ.get('HH_CLIENT_SECRET', '')
    HH_REDIRECT_URI=os.environ.get('HH_REDIRECT_URI', '')