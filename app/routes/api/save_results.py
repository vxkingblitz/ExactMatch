from flask import Blueprint, request, jsonify, current_app, session
from app.models import db, SearchQuery, Resume, User
from datetime import datetime

save_bp = Blueprint("save", __name__, url_prefix="/api/save")

@save_bp.route("/save_results", methods=["POST"])
def save_results():
    try:
        uid = session.get("user_id")
        if not uid:
            return jsonify({"error": "Unauthorized"}), 401

        user = User.query.get(uid)
        if not user:
            return jsonify({"error": "User not found"}), 404

        data = request.json
        specialization = data.get("specialization")
        vacancy_id = data.get("vacancy_id", "")
        keywords = data.get("keywords", "")
        job_description = data.get("job_description")
        source = data.get("source", "responses")
        resumes = data.get("resumes", [])

        search = SearchQuery(
            user_id=user.id,
            specialization=specialization,
            vacancy_id=vacancy_id,
            keywords=keywords,
            job_description=job_description,
            source=source,
            created_at=datetime.now()
        )
        db.session.add(search)
        db.session.flush()  # получаем search.id

        for r in resumes:
            resume = Resume(
                search_id=search.id,
                resume_id=r.get("resume_id"),
                name=r.get("name"),
                age=r.get("age"),
                area=r.get("area"),
                gender=r.get("gender"),
                position=r.get("position"),
                experience=r.get("experience"),
                education=r.get("education"),
                salary=r.get("salary"),
                score=r.get("score"),
                comment=r.get("comment"),
                resume_url=r.get("resume_url"),
            )
            db.session.add(resume)

        db.session.commit()

        return jsonify({"message": "Результаты сохранены", "search_id": search.id})

    except Exception as e:
        current_app.logger.error(f"Ошибка сохранения результатов: {e}")
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

