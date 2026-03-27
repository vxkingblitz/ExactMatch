from flask_sqlalchemy import SQLAlchemy
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    hh_user_id = db.Column(db.String, unique=True, nullable=False)
    access_token = db.Column(db.String, nullable=False)
    refresh_token = db.Column(db.String, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    first_name = db.Column(db.String(255))
    last_name = db.Column(db.String(255))
    
    search_queries = db.relationship("SearchQuery", backref="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} hh_user_id={self.hh_user_id}>"


class SearchQuery(db.Model):
    __tablename__ = "search_queries"
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)  # связь с User
    
    specialization = db.Column(db.String(255))
    vacancy_id = db.Column(db.String(255))
    keywords = db.Column(db.String(255))
    job_description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    source = db.Column(db.String, nullable=False, default="responses")

    resumes = db.relationship("Resume", backref="search", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<SearchQuery id={self.id} user_id={self.user_id}>"


class Resume(db.Model):
    __tablename__ = "resumes"
    
    id = db.Column(db.Integer, primary_key=True)
    search_id = db.Column(db.Integer, db.ForeignKey("search_queries.id"), nullable=False)  # связь с SearchQuery
    
    resume_id = db.Column(db.String)
    resume_url = db.Column(db.String)
    name = db.Column(db.String)
    position = db.Column(db.String)
    age = db.Column(db.String)
    gender = db.Column(db.String)
    area = db.Column(db.String)
    experience = db.Column(db.JSON)   
    education = db.Column(db.JSON)  
    salary = db.Column(db.JSON)
    score = db.Column(db.Float)
    comment = db.Column(db.Text)

    def __repr__(self):
        return f"<Resume id={self.id} search_id={self.search_id} name={self.name}>"
