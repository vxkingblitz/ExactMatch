from app.models import TestResume

UNIVERSITIES_BY_CITY = {
    "Москва": [
        ("МГТУ им. Н.Э. Баумана", "Информатика и системы управления", "Прикладная математика", 2018),
        ("МГУ им. М.В. Ломоносова", "ВМК", "Прикладная математика и информатика", 2019),
        ("НИУ ВШЭ", "Факультет компьютерных наук", "Программная инженерия", 2020),
        ("МИРЭА", "Институт информационных технологий", "Информатика и вычислительная техника", 2017),
    ],
    "Санкт-Петербург": [
        ("СПбГУ", "Математико-механический факультет", "Механика и математическое моделирование", 2018),
        ("ИТМО", "Факультет программной инженерии", "Программная инженерия", 2019),
        ("СПбПУ", "Институт компьютерных наук", "Информатика", 2016),
    ],
    "Казань": [
        ("КФУ", "Институт вычислительной математики", "Прикладная информатика", 2019),
        ("КНИТУ", "Факультет информационных технологий", "Информационные системы", 2018),
    ],
    "Екатеринбург": [
        ("УрФУ", "Институт радиоэлектроники и информационных технологий", "Прикладная информатика", 2017),
        ("УГМУ", "Факультет информационных технологий", "Прикладная информатика", 2018),
    ],
}

DEFAULT_UNIVERSITIES = UNIVERSITIES_BY_CITY["Москва"]

def build_education(area: str, seed_key: str) -> dict:
    pool = UNIVERSITIES_BY_CITY.get(area, DEFAULT_UNIVERSITIES)
    idx = abs(hash(seed_key)) % len(pool)
    name, faculty, specialization, year = pool[idx]
    return {
        "level": {"id": "higher", "name": "Высшее"},
        "primary": [
            {
                "name": name,
                "organization": faculty,
                "result": specialization,
                "year": year,
            }
        ],
    }

def infer_industry(position: str = "", description: str = "", company: str = "") -> str:
    text = f"{position} {description} {company}".lower()
    rules = [
        (("аналит", "bi", "data analyst", "tableau", "power bi", "sql"), "IT / Аналитика данных"),
        (("qa", "тест", "test", "pytest", "selenium"), "IT / Тестирование ПО"),
        (("devops", "sre", "kubernetes", "terraform"), "IT / DevOps и инфраструктура"),
        (("frontend", "react", "vue", "angular"), "IT / Frontend-разработка"),
        (("python", "backend", "java", "разработчик", "developer", "программист"), "IT / Разработка ПО"),
        (("дизайн", "design", "figma", "ux", "ui"), "Дизайн и креатив"),
        (("маркет", "smm", "seo", "performance"), "Маркетинг и реклама"),
        (("product", "продукт", "project manager", "pm"), "Управление продуктом"),
        (("бухгал", "1с", "налог", "учет"), "Финансы и учёт"),
        (("юрист", "legal", "договор"), "Юриспруденция"),
        (("hr", "рекрут", "подбор", "кадр"), "HR и подбор персонала"),
        (("инженер", "пто", "конструктор", "производ"), "Промышленность и инжиниринг"),
        (("сисадмин", "linux", "windows server"), "IT / Системное администрирование"),
    ]
    for keywords, industry in rules:
        if any(k in text for k in keywords):
            return industry
    return "IT / Информационные технологии"

def enrich_experience(experience, default_city: str, position: str = "") -> list:
    enriched = []
    for item in experience or []:
        if not isinstance(item, dict):
            enriched.append(item)
            continue
        exp = dict(item)
        if isinstance(exp.get("industry"), dict):
            exp["industry"] = exp["industry"].get("name") or infer_industry(
                exp.get("position", position),
                exp.get("description", ""),
                exp.get("company", ""),
            )
        elif not exp.get("industry"):
            exp["industry"] = infer_industry(
                exp.get("position", position),
                exp.get("description", ""),
                exp.get("company", ""),
            )
        if isinstance(exp.get("area"), dict):
            exp["location"] = exp["area"].get("name") or default_city
        elif not exp.get("location"):
            exp["location"] = default_city
        enriched.append(exp)
    return enriched

def make_test_resume(
    external_id,
    name,
    age,
    area,
    position,
    gender,
    salary_amount,
    months,
    experience,
    skills,
    skill_set,
    professional_roles,
    work_format=None,
    education=None,
):
    return TestResume(
        external_id=external_id,
        resume_url=f"https://example.local/resumes/{external_id}",
        name=name,
        age=age,
        area=area,
        position=position,
        gender=gender,
        salary={"amount": salary_amount, "currency": "RUR"},
        total_experience={"months": months},
        experience=enrich_experience(experience, area, position),
        education=education or build_education(area, external_id),
        employment_form=["Полная занятость"],
        work_format=work_format or ["Удаленно"],
        skills=skills,
        schedule="Полный день",
        skill_set=skill_set,
        professional_roles=professional_roles,
    )

def apply_education_and_experience_defaults(resume: TestResume) -> None:
    area = resume.area or "Москва"
    edu = resume.education or {}
    primary = edu.get("primary") or []
    needs_edu = (
        not primary
        or (len(primary) == 1 and (primary[0].get("name") or "").startswith("ВУЗ"))
        or not primary[0].get("year")
    )
    if needs_edu:
        resume.education = build_education(area, resume.external_id or str(resume.id))
    resume.experience = enrich_experience(
        resume.experience,
        area,
        resume.position or "",
    )
