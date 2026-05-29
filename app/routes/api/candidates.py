from flask import Blueprint, request, jsonify, current_app, session
from app.models import TestCandidate, TestResume, Resume, db

candidates_bp = Blueprint('candidates', __name__, url_prefix='/api/candidates')

@candidates_bp.route("/", methods=["GET"])
def get_candidates():
    candidates = TestCandidate.query.all()
    return jsonify([c.to_dict() for c in candidates])

@candidates_bp.route("/hire", methods=["POST"])
def hire_candidate():
    data = request.get_json(silent=True) or {}

    raw_id = data.get("resume_id")
    if raw_id is None:
        return jsonify({"error": "Resume not found"}), 404

    existing_candidate = TestCandidate.query.filter_by(resume_id=raw_id).first()
    if existing_candidate:
        return jsonify({"error": "Кандидат уже добавлен по этому резюме"}), 400

    test_resume = None
    try:
        test_resume = TestResume.query.filter_by(id=int(raw_id)).first()
    except (TypeError, ValueError):
        pass
    if not test_resume:
        test_resume = TestResume.query.filter_by(external_id=str(raw_id)).first()
    if not test_resume:
        return jsonify({"error": "Resume not found"}), 404

    name = test_resume.name
    age = test_resume.age
    position = test_resume.position

    candidate = TestCandidate(
        name=name,
        age=age,
        position=position,
        resume_id=raw_id,
    )
    db.session.add(candidate)
    db.session.commit()

    return jsonify(candidate.to_dict()), 201
    
@candidates_bp.route("/<int:candidate_id>/statistics/", methods=["GET", "PATCH"])
def candidate_statistics(candidate_id):
    candidate = TestCandidate.query.filter_by(id=candidate_id).first()
    if not candidate:
        return jsonify({"error": "Candidate not found"}), 404

    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        stat_fields = (
            "lateness",
            "deadline_misses",
            "work_quality",
            "task_speed",
            "communication",
            "adaptability",
        )
        for field in stat_fields:
            if field in data:
                value = data[field]
                if value is None:
                    setattr(candidate, field, 0)
                else:
                    try:
                        value = int(value)
                    except (TypeError, ValueError):
                        return jsonify({"error": f"Invalid value for {field}"}), 400
                    setattr(candidate, field, max(0, min(10, value)))
        db.session.commit()

    return jsonify({
        "lateness": candidate.lateness or 0,
        "deadline_misses": candidate.deadline_misses or 0,
        "work_quality": candidate.work_quality or 0,
        "task_speed": candidate.task_speed or 0,
        "communication": candidate.communication or 0,
        "adaptability": candidate.adaptability or 0,
    })