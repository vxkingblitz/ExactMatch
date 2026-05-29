from flask import Blueprint, request, jsonify, session
from app.models import SearchQuery, Resume, User

db_bp = Blueprint("db", __name__, url_prefix="/api/db")

@db_bp.route("/searches", methods=["GET"])
def get_searches():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    specialization = request.args.get("specialization")
    keywords = request.args.get("keywords")

    query = SearchQuery.query.filter_by(user_id=uid)

    if specialization:
        query = query.filter(SearchQuery.specialization.ilike(f"%{specialization}%"))
    if keywords:
        query = query.filter(SearchQuery.keywords.ilike(f"%{keywords}%"))

    searches = query.order_by(SearchQuery.created_at.desc()).all()

    return jsonify([
        {
            "id": s.id,
            "specialization": s.specialization,
            "keywords": s.keywords,
            "job_description": s.job_description,
            "created_at": s.created_at.isoformat(),
            "source": s.source
        }
        for s in searches
    ])


@db_bp.route("/search/<int:search_id>/resumes", methods=["GET"])
def get_resumes(search_id):
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    search = SearchQuery.query.filter_by(id=search_id, user_id=uid).first()
    if not search:
        return jsonify({"error": "Search not found"}), 404

    resumes = Resume.query.filter_by(search_id=search.id).all()
    return jsonify([
        {
            "db_id": r.id,
            "id": r.id,
            "name": r.name,
            "age": r.age,
            "area": r.area,
            "gender": r.gender,
            "position": r.position,
            "experience": r.experience,
            "education": r.education,
            "salary": r.salary,
            "score": r.score,
            "comment": r.comment,
            "resume_url": r.resume_url
        }
        for r in resumes
    ])
