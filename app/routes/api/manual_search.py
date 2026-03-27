from flask import Blueprint, request, jsonify, current_app, session

manual_search_bp = Blueprint('manual_search', __name__, url_prefix='/api/manual_search')

@manual_search_bp.route("/search-resumes", methods=["GET"])
def search_resumes():
    try:
        user_id = session.get('user_id')
        params = {}

        text_values = request.args.getlist("text")
        logic_values = request.args.getlist("text.logic")
        field_values = request.args.getlist("text.field")
        period_values = request.args.getlist("text.period")

        text_blocks = []
        for i, text in enumerate(text_values):
            block = {
                "text": text.strip(),
                "text.logic": logic_values[i] if i < len(logic_values) else "",
                "text.field": field_values[i] if i < len(field_values) else "",
                "text.period": period_values[i] if i < len(period_values) else "",
            }
            text_blocks.append(block)

        if text_blocks:
            params["text_blocks"] = text_blocks

        for key, values in request.args.lists():
            if key.startswith("text"):
                continue
            filtered = [v.strip() for v in values if v.strip()]
            if not filtered:
                continue
            if key in ['area', 'professional_role']:
                params[key] = filtered
            else:
                params[key] = filtered[0]

        page = int(params.get("page", 0))
        
        job_description = params.pop("job_description", "Найди лучшего среди них опираясь на опыт, навыки и образование")
        specialization = params.pop("specialization", "")
        salary_to = params.get("salary_to", "250 000")

        resumes = current_app.hh_service.search_resumes(params, user=user_id)

        evaluated = []
        if resumes:
            results = current_app.gemini_service.evaluate_resumes(
                resumes, job_description, specialization, salary_to, batch_size=5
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

@manual_search_bp.route("/areas", methods=["GET"])
def get_areas():
    try:
        areas = current_app.hh_service.get_areas()
        return jsonify(areas)
    except Exception as e:
        current_app.logger.error(f"Ошибка при получении списка регионов: {e}")
        return jsonify({"error": str(e)}), 500

@manual_search_bp.route("/professional-roles", methods=["GET"])
def get_professional_roles():
    try:
        roles = current_app.hh_service.get_professional_roles()
        return jsonify(roles)
    
    except Exception as e:
        current_app.logger.error(f"Ошибка при получении профессиональных ролей: {e}")
        fallback_roles = [
            {"id": "96", "name": "Инженер"},
            {"id": "1", "name": "Программист"},
            {"id": "2", "name": "Дизайнер"},
            {"id": "3", "name": "Менеджер"},
            {"id": "4", "name": "Аналитик"},
            {"id": "5", "name": "Тестировщик"},
            {"id": "6", "name": "Маркетолог"},
            {"id": "7", "name": "Бухгалтер"},
            {"id": "8", "name": "Юрист"}
        ]
        return jsonify(fallback_roles)