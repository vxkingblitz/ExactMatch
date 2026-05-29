from flask import Blueprint, request, jsonify, current_app, session


responses_bp = Blueprint('responses', __name__, url_prefix='/api/responses')

@responses_bp.route("/vacancies", methods=["GET"])
def get_vacancies():
    user_id = session.get('user_id')
    try:
        vacancies = current_app.hh_service.get_vacancies(user=user_id)
        results = [
            {
                "vacancy_id": v.get("id"),
                "vacancy_name": v.get("name"),
            }
            for v in vacancies
        ]
        return jsonify(results)
    except Exception as e:
        current_app.logger.error(f"Ошибка при получении вакансий: {e}")
        return jsonify({"error": "Не удалось загрузить вакансии"}), 500

@responses_bp.route('/rate-responses', methods=["POST"])
def search_simple():
    user_id = session.get('user_id')
    data = request.json
    vacancy_id = data.get("vacancy_id")
    vacancy_name = data.get("vacancy_name")
    job_description = data.get("description", "Найди наиболее подходящего среди них")

    if not vacancy_id:
        return jsonify({"error": "Номер вакансии не указан"}), 400
    
    vacancy_info = current_app.hh_service.get_vacancy_info(vacancy_id, user=user_id)

    responses = current_app.hh_service.get_responses(vacancy_id, user=user_id)
    if not responses:
        return jsonify([])
    
    llm_answer = current_app.gemini_service.evaluate_responses(responses, vacancy_info, job_description, vacancy_name, batch_size=5)

    results = []
    for r, l in zip(responses, llm_answer):
        results.append({
            "id": r.get("id"),
            "resume_external_id": r.get("resume_external_id"),
            "resume_url": r.get("resume_url"),
            "name": r.get("name") or "Имя скрыто",
            "age": r.get("age"),
            "gender": r.get("gender"),
            "position": r.get("position"),
            "area": r.get("area", "—"),
            "total_experience": r.get("total_experience"),
            "experience": r.get("experience", []),
            "education": r.get("education", {}),
            "salary": r.get("salary"),
            "score": l.get("score", 0),
            "comment": l.get("comment", "")
        })

    return jsonify(results)
