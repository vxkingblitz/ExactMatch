from flask import Blueprint, request, jsonify, current_app, session
from app.models import TestCandidate, TestResume, Resume, db
from datetime import datetime, timedelta

candidates_bp = Blueprint('candidates', __name__, url_prefix='/api/candidates')

@candidates_bp.route("/", methods=["GET"])
def get_candidates():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401
    candidates = TestCandidate.query.all()
    return jsonify([c.to_dict() for c in candidates])

@candidates_bp.route("/hire", methods=["POST"])
def hire_candidate():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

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

    today = datetime.now()
    week1_start = today.replace(day=today.day - today.weekday())
    week1_end = week1_start + timedelta(days=7)
    week2_start = week1_end + timedelta(days=1)
    week2_end = week2_start + timedelta(days=7)
    week3_start = week2_end + timedelta(days=1)
    week3_end = week3_start + timedelta(days=7)
    week4_start = week3_end + timedelta(days=1)
    week4_end = week4_start + timedelta(days=7)

    candidate = TestCandidate(
        name=name,
        age=age,
        position=position,
        resume_id=raw_id,
        goals=[
            {"week": 1, "StartDate": week1_start.strftime("%Y-%m-%d"), "EndDate": week1_end.strftime("%Y-%m-%d"), "lateness": 0, "deadline_misses": 0, "work_quality": 0, "task_speed": 0, "communication": 0, "adaptability": 0},
            {"week": 2, "StartDate": week2_start.strftime("%Y-%m-%d"), "EndDate": week2_end.strftime("%Y-%m-%d"), "lateness": 0, "deadline_misses": 0, "work_quality": 0, "task_speed": 0, "communication": 0, "adaptability": 0},
            {"week": 3, "StartDate": week3_start.strftime("%Y-%m-%d"), "EndDate": week3_end.strftime("%Y-%m-%d"), "lateness": 0, "deadline_misses": 0, "work_quality": 0, "task_speed": 0, "communication": 0, "adaptability": 0},
            {"week": 4, "StartDate": week4_start.strftime("%Y-%m-%d"), "EndDate": week4_end.strftime("%Y-%m-%d"), "lateness": 0, "deadline_misses": 0, "work_quality": 0, "task_speed": 0, "communication": 0, "adaptability": 0}
        ],
    )
    db.session.add(candidate)
    db.session.commit()

    return jsonify(candidate.to_dict()), 201
    
STAT_FIELDS = (
    "lateness",
    "deadline_misses",
    "work_quality",
    "task_speed",
    "communication",
    "adaptability",
)


def _clamp_stat(value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(10, value))


def _normalize_goals(goals):
    if not isinstance(goals, list):
        return []
    normalized = []
    for item in goals:
        if not isinstance(item, dict):
            continue
        week = {
            "week": item.get("week"),
            "StartDate": item.get("StartDate"),
            "EndDate": item.get("EndDate"),
        }
        for field in STAT_FIELDS:
            week[field] = _clamp_stat(item.get(field, 0))
        normalized.append(week)
    return normalized


@candidates_bp.route("/<int:candidate_id>/statistics/", methods=["GET", "PATCH"])
def candidate_statistics(candidate_id):
    candidate = TestCandidate.query.filter_by(id=candidate_id).first()
    if not candidate:
        return jsonify({"error": "Candidate not found"}), 404

    if request.method == "PATCH":
        data = request.get_json(silent=True) or {}
        if "goals" not in data:
            return jsonify({"error": "Missing goals"}), 400
        candidate.goals = _normalize_goals(data["goals"])
        db.session.commit()

    return jsonify({"goals": _normalize_goals(candidate.goals or [])})