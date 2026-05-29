from flask import Blueprint, request, jsonify, current_app, session
from app.models import TestCandidate

candidates_bp = Blueprint('candidates', __name__, url_prefix='/api/candidates')

@candidates_bp.route("/", methods=["GET"])
def get_candidates():
    candidates = TestCandidate.query.all()
    return jsonify([c.to_dict() for c in candidates])