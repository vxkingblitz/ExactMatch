from app.models import (
    db,
    TestArea,
    TestProfessionalRole,
    TestResume,
    TestVacancy,
    TestVacancyResponse,
    TestCandidate,
)


def _seed_candidates_if_empty():
    if TestCandidate.query.first() is not None:
        return

    candidates = [
        TestCandidate(
            first_name="Иван",
            last_name="Смирнов",
            age=27,
            position="Python Backend Developer",
        ),
        TestCandidate(
            first_name="Анна",
            last_name="Петрова",
            age=25,
            position="Data Analyst",
        ),
        TestCandidate(
            first_name="Олег",
            last_name="Кузнецов",
            age=24,
            position="QA Engineer",
        ),
        TestCandidate(
            first_name="Мария",
            last_name="Волкова",
            age=30,
            position="Senior Python Developer",
        ),
    ]
    db.session.add_all(candidates)
    db.session.commit()


def _ensure_response_links():
    links = [
        ("vac-101", ["res-201", "res-204"]),
        ("vac-102", ["res-202", "res-201"]),
        ("vac-103", ["res-203"]),
    ]
    for vac_id, resume_ids in links:
        vacancy = TestVacancy.query.filter_by(external_id=vac_id).first()
        if vacancy is None:
            continue
        for resume_id in resume_ids:
            resume = TestResume.query.filter_by(external_id=resume_id).first()
            if resume is None:
                continue
            exists = TestVacancyResponse.query.filter_by(
                vacancy_id=vacancy.id,
                resume_id=resume.id,
            ).first()
            if exists is None:
                db.session.add(
                    TestVacancyResponse(
                        vacancy_id=vacancy.id,
                        resume_id=resume.id,
                    )
                )
    db.session.commit()


def seed_test_data_if_empty():
    if (
        TestVacancy.query.filter_by(external_id="vac-101").first() is not None
        or TestResume.query.filter_by(external_id="res-201").first() is not None
    ):
        _seed_candidates_if_empty()
        _ensure_response_links()
        return

    vacancies = [
        TestVacancy(
            external_id="vac-101",
            name="Python Backend Developer",
            description="Разработка backend-сервисов на Python, FastAPI, PostgreSQL, Docker.",
            experience={"id": "between1And3", "name": "От 1 года до 3 лет"},
            salary={"from": 180000, "to": 260000, "currency": "RUR", "gross": False},
            professional_roles=[{"id": "1", "name": "Программист, разработчик"}],
            schedule={"id": "fullDay", "name": "Полный день"},
            employment={"id": "full", "name": "Полная занятость"},
            work_schedule_by_days=[],
            work_format=[{"id": "remote", "name": "Удаленно"}],
            working_hours=[],
            key_skills=[{"name": "Python"}, {"name": "FastAPI"}, {"name": "PostgreSQL"}],
        ),
        TestVacancy(
            external_id="vac-102",
            name="Data Analyst",
            description="Анализ данных, SQL, визуализация, подготовка отчетности.",
            experience={"id": "between1And3", "name": "От 1 года до 3 лет"},
            salary={"from": 140000, "to": 210000, "currency": "RUR", "gross": False},
            professional_roles=[{"id": "156", "name": "Аналитик"}],
            schedule={"id": "fullDay", "name": "Полный день"},
            employment={"id": "full", "name": "Полная занятость"},
            work_schedule_by_days=[],
            work_format=[{"id": "hybrid", "name": "Гибрид"}],
            working_hours=[],
            key_skills=[{"name": "SQL"}, {"name": "Power BI"}, {"name": "Python"}],
        ),
        TestVacancy(
            external_id="vac-103",
            name="QA Engineer",
            description="Тестирование web-приложений, автотесты на Python, API тестирование.",
            experience={"id": "noExperience", "name": "Нет опыта"},
            salary={"from": 100000, "to": 170000, "currency": "RUR", "gross": False},
            professional_roles=[{"id": "124", "name": "Тестировщик"}],
            schedule={"id": "fullDay", "name": "Полный день"},
            employment={"id": "full", "name": "Полная занятость"},
            work_schedule_by_days=[],
            work_format=[{"id": "office", "name": "Офис"}],
            working_hours=[],
            key_skills=[{"name": "Pytest"}, {"name": "Postman"}, {"name": "API"}],
        ),
    ]

    resumes = [
        TestResume(
            external_id="res-201",
            resume_url="https://example.local/resumes/res-201",
            name="Иван Смирнов",
            age=27,
            area="Москва",
            position="Python Backend Developer",
            gender="Мужской",
            salary={"amount": 220000, "currency": "RUR"},
            total_experience={"months": 52},
            experience=[
                {"company": "TechNova", "position": "Backend Developer", "duration": "2 года"},
                {"company": "CloudTeam", "position": "Python Developer", "duration": "2 года 4 месяца"},
            ],
            education={"level": "higher", "primary": [{"name": "МГТУ им. Баумана"}]},
            employment_form=["Полная занятость"],
            work_format=["Удаленно", "Гибрид"],
            skills="Python, FastAPI, PostgreSQL, Docker, Redis",
            schedule="Полный день",
            skill_set=["Python", "FastAPI", "PostgreSQL", "Docker", "Redis"],
            professional_roles=["Программист, разработчик"],
        ),
        TestResume(
            external_id="res-202",
            resume_url="https://example.local/resumes/res-202",
            name="Анна Петрова",
            age=25,
            area="Санкт-Петербург",
            position="Data Analyst",
            gender="Женский",
            salary={"amount": 170000, "currency": "RUR"},
            total_experience={"months": 38},
            experience=[
                {"company": "DataLine", "position": "BI Analyst", "duration": "1 год 8 месяцев"},
                {"company": "Retail AI", "position": "Data Analyst", "duration": "1 год 6 месяцев"},
            ],
            education={"level": "higher", "primary": [{"name": "СПбГУ"}]},
            employment_form=["Полная занятость"],
            work_format=["Гибрид"],
            skills="SQL, Python, Power BI, Tableau, A/B тесты",
            schedule="Полный день",
            skill_set=["SQL", "Python", "Power BI", "Tableau", "A/B тесты"],
            professional_roles=["Аналитик"],
        ),
        TestResume(
            external_id="res-203",
            resume_url="https://example.local/resumes/res-203",
            name="Олег Кузнецов",
            age=24,
            area="Казань",
            position="QA Engineer",
            gender="Мужской",
            salary={"amount": 130000, "currency": "RUR"},
            total_experience={"months": 22},
            experience=[
                {"company": "SoftCheck", "position": "QA Engineer", "duration": "1 год 10 месяцев"},
            ],
            education={"level": "higher", "primary": [{"name": "КФУ"}]},
            employment_form=["Полная занятость"],
            work_format=["Офис"],
            skills="Manual testing, API testing, Postman, Pytest, Selenium",
            schedule="Полный день",
            skill_set=["Manual testing", "API testing", "Postman", "Pytest", "Selenium"],
            professional_roles=["Тестировщик"],
        ),
        TestResume(
            external_id="res-204",
            resume_url="https://example.local/resumes/res-204",
            name="Мария Волкова",
            age=30,
            area="Москва",
            position="Senior Python Developer",
            gender="Женский",
            salary={"amount": 300000, "currency": "RUR"},
            total_experience={"months": 86},
            experience=[
                {"company": "FinCloud", "position": "Senior Backend Developer", "duration": "4 года"},
                {"company": "MarketLab", "position": "Python Developer", "duration": "3 года 2 месяца"},
            ],
            education={"level": "higher", "primary": [{"name": "НИУ ВШЭ"}]},
            employment_form=["Полная занятость"],
            work_format=["Удаленно"],
            skills="Python, Django, FastAPI, Kubernetes, PostgreSQL",
            schedule="Полный день",
            skill_set=["Python", "Django", "FastAPI", "Kubernetes", "PostgreSQL"],
            professional_roles=["Программист, разработчик"],
        ),
    ]

    areas = [
        TestArea(external_id="1", name="Москва", type="city", region="Москва"),
        TestArea(external_id="2", name="Санкт-Петербург", type="city", region="Санкт-Петербург"),
        TestArea(external_id="88", name="Казань", type="city", region="Казань"),
        TestArea(external_id="3", name="Екатеринбург", type="city", region="Екатеринбург"),
        TestArea(external_id="113", name="Россия", type="country", region="Россия"),
    ]

    roles = [
        TestProfessionalRole(external_id="1", name="Программист, разработчик", category="IT"),
        TestProfessionalRole(external_id="124", name="Тестировщик", category="IT"),
        TestProfessionalRole(external_id="156", name="Аналитик", category="Аналитика"),
    ]

    db.session.add_all(vacancies + resumes + areas + roles)
    db.session.flush()
    _seed_candidates_if_empty()
    _ensure_response_links()
