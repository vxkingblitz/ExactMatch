from app.models import (
    db,
    TestArea,
    TestProfessionalRole,
    TestResume,
    TestVacancy,
    TestVacancyResponse,
)
from app.seed_helpers import (
    apply_education_and_experience_defaults,
    enrich_experience,
    make_test_resume,
)
from app.seed_search_pool import (
    PROFESSIONAL_ROLES,
    _SEARCH_POOL_PRIOR_JOBS,
    build_search_pool_resumes,
)

VACANCY_DESCRIPTIONS = {
    "vac-101": """Компания развивает платформу B2B-аналитики и ищет Python Backend Developer в продуктовую команду из 8 человек.

Обязанности:
— проектирование и разработка REST/JSON API на FastAPI;
— интеграция с PostgreSQL, Redis, очередями сообщений (RabbitMQ/Kafka);
— написание unit- и integration-тестов (pytest), участие в code review;
— оптимизация производительности сервисов, профилирование узких мест;
— участие в декомпозиции задач, оценке сроков и технических RFC;
— сопровождение релизов в Docker/Kubernetes, базовая настройка CI/CD.

Требования:
— опыт коммерческой разработки на Python от 2 лет;
— уверенное владение FastAPI или Django REST, SQLAlchemy;
— понимание транзакций, индексов, миграций в PostgreSQL;
— опыт работы с Docker, Git, Linux;
— умение читать чужой код и документировать API (OpenAPI/Swagger).

Будет плюсом: опыт с asyncio, Celery, Prometheus/Grafana, микросервисной архитектурой, OAuth2/JWT.

Условия: удалённая работа по МСК, гибкое начало дня, ДМС после испытательного срока, обучение за счёт компании.""",
    "vac-102": """В аналитический департамент e-commerce требуется Data Analyst для поддержки продуктовых и маркетинговых команд.

Обязанности:
— построение витрин данных и регулярной отчётности в Power BI / Tableau;
— ad-hoc аналитика: воронки, когорты, retention, unit-экономика;
— написание сложных SQL-запросов (окна, CTE, оптимизация);
— подготовка гипотез для A/B-тестов, расчёт статистической значимости;
— визуализация инсайтов для стейкхолдеров, защита рекомендаций на review;
— взаимодействие с инженерами данных по качеству и SLA датасетов.

Требования:
— опыт аналитика от 1,5 лет в продукте, финтехе или ритейле;
— продвинутый SQL (PostgreSQL / ClickHouse / BigQuery);
— Python (pandas, numpy) для автоматизации отчётов;
— опыт дашбордов в Power BI или Tableau;
— понимание метрик продукта (DAU, LTV, CAC, конверсии).

Будет плюсом: dbt, Airflow, опыт с ML-оценкой uplift, английский B1+.

Формат: гибрид 2/3 в офисе (Москва или Санкт-Петербург), полная занятость.""",
    "vac-103": """Команда качества выпускает новый личный кабинет и ищет QA Engineer (manual + automation).

Обязанности:
— тестирование web и API (REST): позитивные, негативные, граничные сценарии;
— составление тест-кейсов, чек-листов, тест-планов, ведение баг-репортов в Jira;
— регрессионное и smoke-тестирование перед релизами;
— автоматизация API/UI на Python (pytest, requests, при необходимости Playwright);
— участие в Agile-церемониях, оценка рисков по качеству на этапе планирования;
— взаимодействие с разработчиками и аналитиками по воспроизведению дефектов.

Требования:
— опыт QA от 1 года (junior+ / middle);
— понимание жизненного цикла разработки, техники тест-дизайна;
— опыт Postman/Insomnia, базовый Git;
— начальный или средний уровень автотестов на Python;
— внимательность к деталям, структурное описание багов.

Будет плюсом: нагрузочное тестирование, Swagger/OpenAPI, опыт в финтехе, ISTQB.

Условия: офис в Казани, полный день, наставник на испытательном сроке 3 месяца.""",
}

VACANCY_META = {
    "vac-101": {
        "name": "Python Backend Developer",
        "experience": {"id": "between1And3", "name": "От 1 года до 3 лет"},
        "salary": {"from": 180000, "to": 260000, "currency": "RUR", "gross": False},
        "professional_roles": [{"id": "1", "name": "Программист, разработчик"}],
        "schedule": {"id": "fullDay", "name": "Полный день"},
        "employment": {"id": "full", "name": "Полная занятость"},
        "work_format": [{"id": "remote", "name": "Удаленно"}],
        "key_skills": [
            {"name": "Python"}, {"name": "FastAPI"}, {"name": "PostgreSQL"},
            {"name": "Docker"}, {"name": "Redis"},
        ],
    },
    "vac-102": {
        "name": "Data Analyst",
        "experience": {"id": "between1And3", "name": "От 1 года до 3 лет"},
        "salary": {"from": 140000, "to": 210000, "currency": "RUR", "gross": False},
        "professional_roles": [{"id": "156", "name": "Аналитик"}],
        "schedule": {"id": "fullDay", "name": "Полный день"},
        "employment": {"id": "full", "name": "Полная занятость"},
        "work_format": [{"id": "hybrid", "name": "Гибрид"}],
        "key_skills": [
            {"name": "SQL"}, {"name": "Power BI"}, {"name": "Python"},
            {"name": "Tableau"}, {"name": "A/B тесты"},
        ],
    },
    "vac-103": {
        "name": "QA Engineer",
        "experience": {"id": "between1And3", "name": "От 1 года до 3 лет"},
        "salary": {"from": 100000, "to": 170000, "currency": "RUR", "gross": False},
        "professional_roles": [{"id": "124", "name": "Тестировщик"}],
        "schedule": {"id": "fullDay", "name": "Полный день"},
        "employment": {"id": "full", "name": "Полная занятость"},
        "work_format": [{"id": "office", "name": "Офис"}],
        "key_skills": [
            {"name": "Pytest"}, {"name": "Postman"}, {"name": "API"},
            {"name": "Selenium"}, {"name": "Jira"},
        ],
    },
}

# 10 откликов на вакансию: external_id резюме
VACANCY_RESPONSE_IDS = {
    "vac-101": [f"res-101-{i:02d}" for i in range(1, 11)],
    "vac-102": [f"res-102-{i:02d}" for i in range(1, 11)],
    "vac-103": [f"res-103-{i:02d}" for i in range(1, 11)],
}

MULTI_EXPERIENCE = {
    "res-101-01": [
        {
            "company": "TechNova",
            "position": "Backend Developer",
            "duration": "2 года 4 мес",
            "description": "FastAPI, PostgreSQL, микросервисы",
        },
        {
            "company": "CodeFactory",
            "position": "Junior Python Developer",
            "duration": "1 год 8 мес",
            "description": "Django, REST API, SQLAlchemy",
        },
    ],
    "res-101-02": [
        {
            "company": "FinCloud",
            "position": "Senior Backend",
            "duration": "4 года",
            "description": "FastAPI, PostgreSQL, микросервисы, code review, высокие нагрузки",
        },
        {
            "company": "DataBridge",
            "position": "Middle Python Developer",
            "duration": "2 года 6 мес",
            "description": "Django REST, Celery, интеграции с внешними API",
        },
    ],
    "res-101-03": [
        {
            "company": "StartHub",
            "position": "Python Developer",
            "duration": "1 год 8 мес",
            "description": "Flask, Celery, Redis",
        },
        {
            "company": "UniLab",
            "position": "Стажёр-разработчик",
            "duration": "1 год 4 мес",
            "description": "Скрипты автоматизации, поддержка внутренних сервисов",
        },
    ],
    "res-101-04": [
        {
            "company": "LogiTech",
            "position": "Backend Engineer",
            "duration": "3 года",
            "description": "FastAPI, RabbitMQ, Docker",
        },
        {
            "company": "WebAgency",
            "position": "Junior Python Developer",
            "duration": "1 год 6 мес",
            "description": "Flask, PostgreSQL, интеграции с CRM",
        },
    ],
    "res-101-06": [
        {
            "company": "BankSoft",
            "position": "Tech Lead",
            "duration": "5 лет",
            "description": "Архитектура, код-ревью, FastAPI",
        },
        {
            "company": "PaySystems",
            "position": "Senior Python Developer",
            "duration": "2 года",
            "description": "Платёжные шлюзы, PostgreSQL, очереди",
        },
        {
            "company": "ITConsult",
            "position": "Python Developer",
            "duration": "1 год 8 мес",
            "description": "Django, интеграции, поддержка legacy",
        },
    ],
    "res-101-07": [
        {
            "company": "RetailPro",
            "position": "Fullstack",
            "duration": "2 года",
            "description": "Python backend + React",
        },
        {
            "company": "StartupBox",
            "position": "Junior Backend",
            "duration": "1 год 6 мес",
            "description": "Flask, Vue, PostgreSQL",
        },
    ],
    "res-101-08": [
        {
            "company": "Enterprise IT",
            "position": "Java Backend",
            "duration": "5 лет",
            "description": "Spring Boot, Kafka, микросервисы",
        },
        {
            "company": "BigBank",
            "position": "Java Developer",
            "duration": "3 года",
            "description": "Spring, Oracle, интеграции",
        },
        {
            "company": "StartCode",
            "position": "Junior Java Developer",
            "duration": "2 года",
            "description": "Java SE, Hibernate, без коммерческого Python",
        },
    ],
    "res-101-09": [
        {
            "company": "DataStart",
            "position": "Python Dev",
            "duration": "2 года",
            "description": "Скрипты, pandas, немного FastAPI",
        },
        {
            "company": "InfoService",
            "position": "Стажёр Python",
            "duration": "8 мес",
            "description": "Парсинг данных, учебные pet-проекты",
        },
    ],
    "res-101-10": [
        {
            "company": "CloudOps",
            "position": "DevOps",
            "duration": "4 года",
            "description": "K8s, Terraform, CI/CD, минимум разработки на Python",
        },
        {
            "company": "HostPro",
            "position": "Системный инженер",
            "duration": "2 года",
            "description": "Linux, мониторинг, bash-автоматизация",
        },
    ],
    "res-102-02": [
        {
            "company": "MarketApp",
            "position": "Product Analyst",
            "duration": "2 года",
            "description": "Когорты, retention, Amplitude",
        },
        {
            "company": "RetailMetrics",
            "position": "Junior Analyst",
            "duration": "1 год 4 мес",
            "description": "Excel, SQL basics, отчёты для маркетинга",
        },
    ],
    "res-102-04": [
        {
            "company": "FinReport",
            "position": "BI Developer",
            "duration": "4 года",
            "description": "ETL, Power BI, DAX",
        },
        {
            "company": "ReportSoft",
            "position": "Reporting Specialist",
            "duration": "2 года",
            "description": "SSRS, Excel, базовый SQL",
        },
    ],
    "res-102-06": [
        {
            "company": "Ecom Giant",
            "position": "Senior Analyst",
            "duration": "5 лет",
            "description": "ClickHouse, Python, A/B",
        },
        {
            "company": "ShopData",
            "position": "Data Analyst",
            "duration": "2 года 6 мес",
            "description": "SQL, Tableau, воронки продаж",
        },
        {
            "company": "AdMetrics",
            "position": "Marketing Analyst",
            "duration": "1 год 8 мес",
            "description": "GA, Excel, медиаотчёты",
        },
    ],
    "res-102-08": [
        {
            "company": "Consult Group",
            "position": "BA",
            "duration": "3 года",
            "description": "Требования, BPMN, слабый SQL",
        },
        {
            "company": "BizSoft",
            "position": "Системный аналитик",
            "duration": "1 год 8 мес",
            "description": "Use cases, Confluence, интервью с заказчиком",
        },
    ],
    "res-102-09": [
        {
            "company": "DataPlatform",
            "position": "Analytics Engineer",
            "duration": "1 год 10 мес",
            "description": "dbt, SQL, BigQuery",
        },
        {
            "company": "LogiBI",
            "position": "Junior BI Analyst",
            "duration": "1 год 2 мес",
            "description": "Power BI, SQL, ETL basics",
        },
    ],
    "res-103-01": [
        {
            "company": "SoftCheck",
            "position": "QA Engineer",
            "duration": "1 год 10 мес",
            "description": "Web, API, Postman, Pytest",
        },
        {
            "company": "TestLab",
            "position": "Стажёр QA",
            "duration": "10 мес",
            "description": "Ручное тестирование, чек-листы, Jira",
        },
    ],
    "res-103-02": [
        {
            "company": "FinQA",
            "position": "AQA",
            "duration": "2 года",
            "description": "Pytest, requests, CI",
        },
        {
            "company": "WebCheck",
            "position": "Manual QA",
            "duration": "1 год 6 мес",
            "description": "Регресс, API через Postman",
        },
    ],
    "res-103-03": [
        {
            "company": "GameStudio",
            "position": "Senior QA",
            "duration": "4 года",
            "description": "Тест-планы, нагрузка, менторинг",
        },
        {
            "company": "MobileGames",
            "position": "QA Engineer",
            "duration": "2 года",
            "description": "Мобильные игры, Charles, регресс",
        },
        {
            "company": "SoftTest",
            "position": "Junior QA",
            "duration": "1 год",
            "description": "Ручное тестирование, баг-репорты",
        },
    ],
    "res-103-05": [
        {
            "company": "BankQA",
            "position": "QA Lead",
            "duration": "5 лет",
            "description": "Процессы, аудит, автоматизация",
        },
        {
            "company": "PayTest",
            "position": "Senior QA",
            "duration": "2 года 6 мес",
            "description": "Финтех, API, pytest",
        },
        {
            "company": "QualityLine",
            "position": "QA Engineer",
            "duration": "1 год 8 мес",
            "description": "Web, SQL для проверки данных",
        },
    ],
    "res-103-06": [
        {
            "company": "MedTech",
            "position": "QA",
            "duration": "2 года 4 мес",
            "description": "Мед. ПО, регресс, документация",
        },
        {
            "company": "HealthIT",
            "position": "Junior QA",
            "duration": "1 год 2 мес",
            "description": "Ручное тестирование, GxP basics",
        },
    ],
    "res-103-10": [
        {
            "company": "Local IT",
            "position": "QA",
            "duration": "2 года",
            "description": "API, pytest, Scrum",
        },
        {
            "company": "WebStudio",
            "position": "Стажёр QA",
            "duration": "10 мес",
            "description": "Чек-листы, smoke-тесты",
        },
    ],
}

def _apply_multi_experience(item):
    ext_id = item[0]
    if ext_id not in MULTI_EXPERIENCE:
        return item
    return (*item[:8], MULTI_EXPERIENCE[ext_id], *item[9:])

def _build_all_resumes():
    backend = [
        ("res-101-01", "Иван Смирнов", 27, "Москва", "Python Backend Developer", "Мужской", 220000, 52,
         [{"company": "TechNova", "position": "Backend Developer", "duration": "2 года 4 мес", "description": "FastAPI, PostgreSQL, микросервисы"}],
         "Python, FastAPI, PostgreSQL, Docker, Redis, pytest",
         ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "pytest"]),
        ("res-101-02", "Мария Волкова", 30, "Москва", "Senior Python Developer", "Женский", 300000, 86,
         [{"company": "FinCloud", "position": "Senior Backend", "duration": "4 года", "description": "Высоконагруженные API, Kubernetes"}],
         "Python, Django, FastAPI, Kubernetes, PostgreSQL, CI/CD",
         ["Python", "Django", "FastAPI", "Kubernetes", "PostgreSQL"]),
        ("res-101-03", "Алексей Орлов", 26, "Санкт-Петербург", "Backend Developer", "Мужской", 200000, 40,
         [{"company": "StartHub", "position": "Python Developer", "duration": "1 год 8 мес", "description": "Flask, Celery, Redis"}],
         "Python, Flask, Celery, Redis, SQLAlchemy",
         ["Python", "Flask", "Celery", "Redis"]),
        ("res-101-04", "Дмитрий Козлов", 29, "Екатеринбург", "Software Engineer", "Мужской", 240000, 60,
         [{"company": "LogiTech", "position": "Backend Engineer", "duration": "3 года", "description": "FastAPI, RabbitMQ, Docker"}],
         "Python, FastAPI, RabbitMQ, Docker, PostgreSQL",
         ["Python", "FastAPI", "RabbitMQ", "Docker"]),
        ("res-101-05", "Елена Соколова", 24, "Москва", "Junior Python Developer", "Женский", 150000, 18,
         [{"company": "WebLab", "position": "Intern/Junior", "duration": "1 год 6 мес", "description": "Django, REST, базовые тесты"}],
         "Python, Django, Git, SQL, основы pytest",
         ["Python", "Django", "Git", "SQL"]),
        ("res-101-06", "Павел Морозов", 32, "Казань", "Team Lead Python", "Мужской", 320000, 96,
         [{"company": "BankSoft", "position": "Tech Lead", "duration": "5 лет", "description": "Архитектура, код-ревью, FastAPI"}],
         "Python, архитектура, FastAPI, PostgreSQL, менторинг",
         ["Python", "FastAPI", "PostgreSQL", "Leadership"]),
        ("res-101-07", "Наталья Белова", 28, "Москва", "Fullstack Developer", "Женский", 210000, 48,
         [{"company": "RetailPro", "position": "Fullstack", "duration": "2 года", "description": "Python backend + React"}],
         "Python, FastAPI, Vue, PostgreSQL, Docker",
         ["Python", "FastAPI", "PostgreSQL", "Docker"]),
        ("res-101-08", "Сергей Громов", 35, "Москва", "Java Developer", "Мужской", 280000, 120,
         [{"company": "Enterprise IT", "position": "Java Backend", "duration": "8 лет", "description": "Spring, Kafka, без Python в проде"}],
         "Java, Spring, Kafka, SQL, базовый Python",
         ["Java", "Spring", "Kafka"]),
        ("res-101-09", "Кирилл Яковлев", 23, "Санкт-Петербург", "Python Developer", "Мужской", 180000, 24,
         [{"company": "DataStart", "position": "Python Dev", "duration": "2 года", "description": "Скрипты, pandas, немного FastAPI"}],
         "Python, pandas, FastAPI, PostgreSQL, Linux",
         ["Python", "pandas", "FastAPI", "PostgreSQL"]),
        ("res-101-10", "Ольга Романова", 31, "Москва", "DevOps Engineer", "Женский", 270000, 84,
         [{"company": "CloudOps", "position": "DevOps", "duration": "4 года", "description": "K8s, Terraform, минимум разработки на Python"}],
         "Kubernetes, Terraform, CI/CD, Docker, bash",
         ["Kubernetes", "Terraform", "Docker"]),
    ]
    analyst = [
        ("res-102-01", "Анна Петрова", 25, "Санкт-Петербург", "Data Analyst", "Женский", 170000, 38,
         [{"company": "DataLine", "position": "BI Analyst", "duration": "1 год 8 мес", "description": "Power BI, SQL, воронки"}],
         "SQL, Python, Power BI, Tableau, A/B тесты",
         ["SQL", "Python", "Power BI", "Tableau", "A/B тесты"]),
        ("res-102-02", "Михаил Чернов", 27, "Москва", "Product Analyst", "Мужской", 195000, 44,
         [{"company": "MarketApp", "position": "Product Analyst", "duration": "2 года", "description": "Когорты, retention, Amplitude"}],
         "SQL, Python, Amplitude, статистика, продуктовые метрики",
         ["SQL", "Python", "Amplitude", "продуктовые метрики"]),
        ("res-102-03", "Виктория Лебедева", 24, "Москва", "Junior Data Analyst", "Женский", 130000, 20,
         [{"company": "ShopAnalytics", "position": "Junior Analyst", "duration": "1 год 4 мес", "description": "Excel, SQL basics, дашборды"}],
         "Excel, SQL, Power BI, основы Python",
         ["Excel", "SQL", "Power BI", "Python"]),
        ("res-102-04", "Артём Новиков", 30, "Екатеринбург", "BI Developer", "Мужской", 210000, 72,
         [{"company": "FinReport", "position": "BI Developer", "duration": "4 года", "description": "ETL, Power BI, DAX"}],
         "Power BI, DAX, SQL, SSIS, моделирование данных",
         ["Power BI", "DAX", "SQL", "ETL"]),
        ("res-102-05", "Ирина Климова", 29, "Казань", "Marketing Analyst", "Женский", 160000, 50,
         [{"company": "AdAgency", "position": "Marketing Analyst", "duration": "2 года 6 мес", "description": "ROI, медиапланирование, GA"}],
         "Google Analytics, Excel, SQL, маркетинговые метрики",
         ["Google Analytics", "Excel", "SQL"]),
        ("res-102-06", "Георгий Савельев", 33, "Москва", "Senior Data Analyst", "Мужской", 250000, 90,
         [{"company": "Ecom Giant", "position": "Senior Analyst", "duration": "5 лет", "description": "ClickHouse, Python, A/B"}],
         "SQL, ClickHouse, Python, pandas, A/B, Tableau",
         ["SQL", "ClickHouse", "Python", "Tableau", "A/B"]),
        ("res-102-07", "Юлия Зайцева", 26, "Санкт-Петербург", "Data Scientist", "Женский", 230000, 42,
         [{"company": "ML Lab", "position": "Data Scientist", "duration": "2 года", "description": "ML-модели, мало BI-отчётности"}],
         "Python, scikit-learn, SQL, pandas, Jupyter",
         ["Python", "scikit-learn", "SQL", "pandas"]),
        ("res-102-08", "Роман Власов", 28, "Москва", "Business Analyst", "Мужской", 185000, 56,
         [{"company": "Consult Group", "position": "BA", "duration": "3 года", "description": "Требования, BPMN, слабый SQL"}],
         "BPMN, UML, Confluence, Jira, базовый SQL",
         ["BPMN", "Jira", "SQL"]),
        ("res-102-09", "Светлана Павлова", 25, "Москва", "Analytics Engineer", "Женский", 200000, 36,
         [{"company": "DataPlatform", "position": "Analytics Engineer", "duration": "1 год 10 мес", "description": "dbt, SQL, BigQuery"}],
         "dbt, SQL, BigQuery, Python, Airflow basics",
         ["dbt", "SQL", "BigQuery", "Python"]),
        ("res-102-10", "Тимур Ахметов", 22, "Казань", "Стажёр аналитик", "Мужской", 90000, 8,
         [{"company": "UniProject", "position": "Стажёр", "duration": "8 мес", "description": "Учебные проекты, Excel"}],
         "Excel, основы SQL, учебные курсы Power BI",
         ["Excel", "SQL"]),
    ]
    qa = [
        ("res-103-01", "Олег Кузнецов", 24, "Казань", "QA Engineer", "Мужской", 130000, 22,
         [{"company": "SoftCheck", "position": "QA Engineer", "duration": "1 год 10 мес", "description": "Web, API, Postman, Pytest"}],
         "Manual testing, API, Postman, Pytest, Selenium",
         ["Manual testing", "API", "Postman", "Pytest", "Selenium"]),
        ("res-103-02", "Алина Фёдорова", 26, "Москва", "QA Automation", "Женский", 175000, 40,
         [{"company": "FinQA", "position": "AQA", "duration": "2 года", "description": "Pytest, requests, CI"}],
         "Pytest, Python, API automation, Git, Jenkins",
         ["Pytest", "Python", "API automation", "Jenkins"]),
        ("res-103-03", "Максим Егоров", 29, "Санкт-Петербург", "Senior QA", "Мужской", 210000, 72,
         [{"company": "GameStudio", "position": "Senior QA", "duration": "4 года", "description": "Тест-планы, нагрузка, менторинг"}],
         "Test design, Jira, Postman, pytest, нагрузочное тестирование",
         ["Test design", "Jira", "Postman", "pytest"]),
        ("res-103-04", "Екатерина Миронова", 23, "Казань", "Junior QA", "Женский", 110000, 14,
         [{"company": "WebStart", "position": "Junior QA", "duration": "1 год 2 мес", "description": "Ручное тестирование, чек-листы"}],
         "Ручное тестирование, Jira, TestRail, основы API",
         ["Ручное тестирование", "Jira", "TestRail"]),
        ("res-103-05", "Игорь Степанов", 31, "Москва", "QA Lead", "Мужской", 240000, 96,
         [{"company": "BankQA", "position": "QA Lead", "duration": "5 лет", "description": "Процессы, аудит, автоматизация"}],
         "QA management, pytest, API, SQL, процессы Agile",
         ["QA management", "pytest", "API", "SQL"]),
        ("res-103-06", "Вероника Крылова", 27, "Екатеринбург", "Manual QA", "Женский", 125000, 34,
         [{"company": "MedTech", "position": "QA", "duration": "2 года 4 мес", "description": "Мед. ПО, регресс, документация"}],
         "Manual QA, медицинские системы, GxP basics, Jira",
         ["Manual QA", "Jira", "регресс"]),
        ("res-103-07", "Денис Попов", 28, "Москва", "SDET", "Мужской", 220000, 58,
         [{"company": "StreamService", "position": "SDET", "duration": "3 года", "description": "Playwright, TypeScript — не Python"}],
         "Playwright, TypeScript, CI/CD, API tests",
         ["Playwright", "TypeScript", "CI/CD"]),
        ("res-103-08", "Людмила Тарасова", 25, "Санкт-Петербург", "QA Engineer", "Женский", 140000, 28,
         [{"company": "EduPlatform", "position": "QA", "duration": "1 год 8 мес", "description": "Web, mobile web, Charles"}],
         "Web testing, Charles Proxy, SQL basics, Postman",
         ["Web testing", "Charles Proxy", "Postman"]),
        ("res-103-09", "Артур Галиев", 30, "Казань", "Support Engineer", "Мужской", 150000, 64,
         [{"company": "HelpDesk Pro", "position": "Support L2", "duration": "4 года", "description": "Тикеты, без формального QA"}],
         "Support, SQL, REST basics, коммуникации",
         ["Support", "SQL", "REST"]),
        ("res-103-10", "Полина Щербакова", 24, "Казань", "QA Engineer", "Женский", 135000, 26,
         [{"company": "Local IT", "position": "QA", "duration": "2 года", "description": "API, pytest, Scrum"}],
         "API testing, pytest, Selenium, Scrum, Allure",
         ["API testing", "pytest", "Selenium", "Allure"]),
    ]

    rows = []
    for item in backend:
        rows.append(
            make_test_resume(
                *_apply_multi_experience(item),
                professional_roles=["Программист, разработчик"],
                work_format=["Удаленно", "Гибрид"],
            )
        )
    for item in analyst:
        rows.append(
            make_test_resume(
                *_apply_multi_experience(item),
                professional_roles=["Аналитик"],
                work_format=["Гибрид", "Офис"],
            )
        )
    for item in qa:
        rows.append(
            make_test_resume(
                *_apply_multi_experience(item),
                professional_roles=["Тестировщик"],
                work_format=["Офис"],
            )
        )
    return rows


def _build_vacancies():
    vacancies = []
    for external_id, meta in VACANCY_META.items():
        vacancies.append(
            TestVacancy(
                external_id=external_id,
                name=meta["name"],
                description=VACANCY_DESCRIPTIONS[external_id],
                experience=meta["experience"],
                salary=meta["salary"],
                professional_roles=meta["professional_roles"],
                schedule=meta["schedule"],
                employment=meta["employment"],
                work_schedule_by_days=[],
                work_format=meta["work_format"],
                working_hours=[],
                key_skills=meta["key_skills"],
            )
        )
    return vacancies


def _sync_vacancy_descriptions():
    for external_id, text in VACANCY_DESCRIPTIONS.items():
        vacancy = TestVacancy.query.filter_by(external_id=external_id).first()
        if vacancy and vacancy.description != text:
            vacancy.description = text
            meta = VACANCY_META[external_id]
            vacancy.name = meta["name"]
            vacancy.key_skills = meta["key_skills"]


def _ensure_response_links():
    for vac_id, resume_ids in VACANCY_RESPONSE_IDS.items():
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


def _remove_legacy_responses():
    """Удаляет старые связи и резюме, не входящие в актуальный набор по 10 шт. на вакансию."""
    allowed = set()
    for ids in VACANCY_RESPONSE_IDS.values():
        allowed.update(ids)

    legacy_ids = {"res-201", "res-202", "res-203", "res-204"}

    for link in TestVacancyResponse.query.all():
        resume = TestResume.query.get(link.resume_id)
        if resume and resume.external_id not in allowed:
            db.session.delete(link)

    for external_id in legacy_ids:
        resume = TestResume.query.filter_by(external_id=external_id).first()
        if resume:
            TestVacancyResponse.query.filter_by(resume_id=resume.id).delete()
            db.session.delete(resume)
    db.session.commit()


def _ensure_professional_roles():
    existing = {r.external_id for r in TestProfessionalRole.query.all()}
    to_add = []
    for external_id, name, category in PROFESSIONAL_ROLES:
        if external_id not in existing:
            to_add.append(
                TestProfessionalRole(
                    external_id=external_id,
                    name=name,
                    category=category,
                )
            )
    if to_add:
        db.session.add_all(to_add)
        db.session.commit()

RESUME_FIT_PATCHES = {
    "res-101-02": {
        "skills": "Python, Django, FastAPI, Kubernetes, PostgreSQL, CI/CD — сильное совпадение с backend-вакансией",
        "skill_set": ["Python", "Django", "FastAPI", "Kubernetes", "PostgreSQL", "CI/CD"],
        "experience": MULTI_EXPERIENCE["res-101-02"]
    },
    "res-101-05": {
        "position": "Junior Python Developer",
        "skills": "Python, Django, Git, SQL — junior, нет FastAPI и Docker в проде",
        "skill_set": ["Python", "Django", "Git", "SQL"],
        "total_experience": {"months": 18},
        "experience": [
            {
                "company": "WebLab",
                "position": "Intern/Junior",
                "duration": "1 год 6 мес",
                "description": "Учебные задачи, простой REST, без FastAPI/PostgreSQL в бою",
            }
        ],
    },
    "res-101-08": {
        "position": "Java Developer",
        "skills": "Java, Spring, Kafka — стек Java, Python только в курсах, не подходит под Python Backend",
        "skill_set": ["Java", "Spring", "Kafka"],
        "experience": MULTI_EXPERIENCE["res-101-08"]
    },
    "res-101-10": {
        "position": "DevOps Engineer",
        "skills": "Kubernetes, Terraform, CI/CD — инфраструктура, почти без разработки на Python",
        "skill_set": ["Kubernetes", "Terraform", "Docker", "CI/CD"],
        "experience": MULTI_EXPERIENCE["res-101-10"],
    },
    "res-102-01": {
        "skills": "SQL, Python, Power BI, Tableau, A/B — сильный профиль аналитика",
        "skill_set": ["SQL", "Python", "Power BI", "Tableau", "A/B тесты"],
    },
    "res-102-10": {
        "position": "Стажёр аналитик",
        "skills": "Excel, основы SQL — стажёр, слабое совпадение с middle аналитиком",
        "skill_set": ["Excel", "SQL"],
        "total_experience": {"months": 8},
    },
    "res-103-01": {
        "skills": "Manual testing, API, Postman, Pytest, Selenium — хороший QA-профиль",
        "skill_set": ["Manual testing", "API", "Postman", "Pytest", "Selenium"],
    },
    "res-103-09": {
        "position": "Support Engineer",
        "skills": "Support, тикеты — не QA, слабое совпадение с вакансией тестировщика",
        "skill_set": ["Support", "SQL", "REST"],
        "experience": [
            {
                "company": "HelpDesk Pro",
                "position": "Support L2",
                "duration": "4 года",
                "description": "Техподдержка, без тест-планов и автотестов",
            }
        ],
    },
    "res-10-03": {
        "skills": "React, Next.js, TypeScript — сильный frontend",
        "skill_set": ["React", "Next.js", "TypeScript", "Performance"],
    },
    "res-10-06": {
        "position": "UI Developer",
        "skills": "HTML, CSS, React basics — junior frontend, слабый уровень",
        "skill_set": ["HTML", "CSS", "React", "JavaScript"],
        "total_experience": {"months": 16},
    },
}

def _sync_resume_education_and_experience():
    for resume in TestResume.query.all():
        apply_education_and_experience_defaults(resume)
    db.session.commit()

def _sync_resume_fit_profiles():
    for external_id, patch in RESUME_FIT_PATCHES.items():
        resume = TestResume.query.filter_by(external_id=external_id).first()
        if not resume:
            continue
        for field, value in patch.items():
            setattr(resume, field, value)
    db.session.commit()

def _sync_multi_experience():
    """Обновляет опыт работы у кандидатов с несколькими местами (в т.ч. уже в БД)."""
    for external_id, experience in MULTI_EXPERIENCE.items():
        resume = TestResume.query.filter_by(external_id=external_id).first()
        if not resume:
            continue
        resume.experience = enrich_experience(
            experience,
            resume.area or "Москва",
            resume.position or "",
        )

    for external_id, prior_jobs in _SEARCH_POOL_PRIOR_JOBS.items():
        resume = TestResume.query.filter_by(external_id=external_id).first()
        if not resume or not resume.experience:
            continue
        current = resume.experience[0]
        if len(resume.experience) > 1:
            continue
        resume.experience = enrich_experience(
            [current, *prior_jobs],
            resume.area or "Москва",
            resume.position or "",
        )
    db.session.commit()

def _upsert_missing_resumes():
    existing = {r.external_id for r in TestResume.query.all()}
    candidates = _build_all_resumes() + build_search_pool_resumes()
    to_add = [r for r in candidates if r.external_id not in existing]
    if to_add:
        db.session.add_all(to_add)
        db.session.commit()


def seed_test_data_if_empty():
    if TestArea.query.first() is None:
        areas = [
            TestArea(external_id="1", name="Москва", type="city", region="Москва"),
            TestArea(external_id="2", name="Санкт-Петербург", type="city", region="Санкт-Петербург"),
            TestArea(external_id="88", name="Казань", type="city", region="Казань"),
            TestArea(external_id="3", name="Екатеринбург", type="city", region="Екатеринбург"),
            TestArea(external_id="113", name="Россия", type="country", region="Россия"),
        ]
        db.session.add_all(areas)

    _ensure_professional_roles()

    if TestVacancy.query.filter_by(external_id="vac-101").first() is None:
        db.session.add_all(_build_vacancies())
        db.session.commit()

    _sync_vacancy_descriptions()
    _upsert_missing_resumes()
    _sync_resume_fit_profiles()
    _sync_multi_experience()
    _sync_resume_education_and_experience()
    _remove_legacy_responses()
    _ensure_response_links()
    db.session.commit()
