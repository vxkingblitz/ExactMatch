from app.models import TestResume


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
        experience=experience,
        education={"level": "higher", "primary": [{"name": "ВУЗ (тестовые данные)"}]},
        employment_form=["Полная занятость"],
        work_format=work_format or ["Удаленно"],
        skills=skills,
        schedule="Полный день",
        skill_set=skill_set,
        professional_roles=professional_roles,
    )
