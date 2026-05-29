import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key'
    

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///ExactMatch.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
    GROQ_MODEL = os.environ.get('GROQ_MODEL', 'llama-3.1-8b-instant')

    HH_EMPLOYER_ID = os.environ.get('HH_EMPLOYER_ID', ' ')

    HH_CLIENT_ID=os.environ.get('HH_CLIENT_ID', '')
    HH_CLIENT_SECRET=os.environ.get('HH_CLIENT_SECRET', '')
    HH_REDIRECT_URI=os.environ.get('HH_REDIRECT_URI', '')