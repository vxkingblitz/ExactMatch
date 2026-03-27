from flask import Blueprint, request, jsonify, current_app, session


smart_search_bp = Blueprint('smart_search', __name__, url_prefix='/api/smart_search')

@smart_search_bp.route("/evaluate", methods=["POST"])
def search_resumes():
    try:
        user_id = session.get('user_id')
        data = request.json or {}
        page = int(data.get("page", 0))
        
        job_description = data.get("description", "")
        specalization = data.get("specialization", "")
        

        params = current_app.gemini_service.build_smart_search(job_description)
        params["per_page"] = 10
        salary_to = data.get("salary_to", "250 000")
        resumes = current_app.hh_service.search_resumes(params, user=user_id)

        evaluated = []
        if resumes:
            results = current_app.gemini_service.evaluate_resumes(
                resumes, job_description, specalization, salary_to, batch_size=5
            )
            for r, eval_data in zip(resumes, results):
                r["score"] = eval_data.get("score", 0)
                r["comment"] = eval_data.get("comment", "")
                evaluated.append(r)

        result = {
            "resumes": evaluated,
            "page": page,
            "count": len(evaluated)
        }

        return jsonify(result)

    except Exception as e:
        current_app.logger.error(f"Ошибка при поиске резюме: {e}")
        return jsonify({"error": str(e)}), 500