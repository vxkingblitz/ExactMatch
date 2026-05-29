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
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(140), nullable=False)

    search_queries = db.relationship("SearchQuery", backref="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} hh_user_id={self.hh_user_id}>"


class SearchQuery(db.Model):
    __tablename__ = "search_queries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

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
    search_id = db.Column(db.Integer, db.ForeignKey("search_queries.id"), nullable=False)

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


class TestVacancy(db.Model):
    __tablename__ = "test_vacancies"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    experience = db.Column(db.JSON)
    salary = db.Column(db.JSON)
    professional_roles = db.Column(db.JSON)
    schedule = db.Column(db.JSON)
    employment = db.Column(db.JSON)
    work_schedule_by_days = db.Column(db.JSON)
    work_format = db.Column(db.JSON)
    working_hours = db.Column(db.JSON)
    key_skills = db.Column(db.JSON)

    responses = db.relationship(
        "TestVacancyResponse",
        back_populates="vacancy",
        cascade="all, delete-orphan",
    )

    def to_list_item(self):
        return {"id": self.external_id, "name": self.name}

    def to_info_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "experience": self.experience or {},
            "salary": self.salary,
            "professional_roles": self.professional_roles or [],
            "schedule": self.schedule or {},
            "employment": self.employment or {},
            "work_schedule_by_days": self.work_schedule_by_days or [],
            "work_format": self.work_format or [],
            "working_hours": self.working_hours or [],
            "key_skills": self.key_skills or [],
        }


class TestResume(db.Model):
    __tablename__ = "test_resumes"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    resume_url = db.Column(db.String)
    name = db.Column(db.String(255))
    age = db.Column(db.Integer)
    area = db.Column(db.String(255))
    position = db.Column(db.String(255))
    gender = db.Column(db.String(64))
    salary = db.Column(db.JSON)
    total_experience = db.Column(db.JSON)
    experience = db.Column(db.JSON)
    education = db.Column(db.JSON)
    employment_form = db.Column(db.JSON)
    work_format = db.Column(db.JSON)
    skills = db.Column(db.Text)
    schedule = db.Column(db.String(128))
    skill_set = db.Column(db.JSON)
    professional_roles = db.Column(db.JSON)

    vacancy_responses = db.relationship(
        "TestVacancyResponse",
        back_populates="resume",
        cascade="all, delete-orphan",
    )

    def to_api_dict(self):
        return {
            "id": self.id,
            "resume_external_id": self.external_id,
            "resume_url": self.resume_url,
            "name": self.name,
            "age": self.age,
            "area": self.area,
            "position": self.position,
            "gender": self.gender,
            "salary": self.salary,
            "total_experience": self.total_experience,
            "experience": self.experience or [],
            "education": self.education or {},
            "employment_form": self.employment_form or [],
            "work_format": self.work_format or [],
            "skills": self.skills,
            "schedule": self.schedule,
            "skill_set": self.skill_set or [],
            "professional_roles": self.professional_roles or [],
        }


class TestVacancyResponse(db.Model):
    __tablename__ = "test_vacancy_responses"

    id = db.Column(db.Integer, primary_key=True)
    vacancy_id = db.Column(db.Integer, db.ForeignKey("test_vacancies.id"), nullable=False)
    resume_id = db.Column(db.Integer, db.ForeignKey("test_resumes.id"), nullable=False)

    vacancy = db.relationship("TestVacancy", back_populates="responses")
    resume = db.relationship("TestResume", back_populates="vacancy_responses")

    __table_args__ = (db.UniqueConstraint("vacancy_id", "resume_id", name="uq_test_vacancy_resume"),)


class TestArea(db.Model):
    __tablename__ = "test_areas"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(32), nullable=False)
    region = db.Column(db.String(255))

    def to_dict(self):
        data = {"id": self.external_id, "name": self.name, "type": self.type}
        if self.region:
            data["region"] = self.region
        return data


class TestProfessionalRole(db.Model):
    __tablename__ = "test_professional_roles"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(255))

    def to_dict(self):
        return {"id": self.external_id, "name": self.name, "category": self.category}

class TestCandidate(db.Model):
    __tablename__ = "test_candidates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    position = db.Column(db.String(255), nullable=False)
    resume_id = db.Column(db.Integer, db.ForeignKey("test_resumes.id"), nullable=False, unique=True)


    lateness = db.Column(db.Integer, nullable=True, default=0)
    deadline_misses = db.Column(db.Integer, nullable=True, default=0)
    work_quality = db.Column(db.Integer, nullable=True, default=0)
    task_speed = db.Column(db.Integer, nullable=True, default=0)
    communication = db.Column(db.Integer, nullable=True, default=0)
    adaptability = db.Column(db.Integer, nullable=True, default=0)

    def __repr__(self):
        return (
            f"<TestCandidate id={self.id} {self.name} "
            f"position={self.position}>"
        )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "position": self.position,
            "resume_id": self.resume_id,
        }