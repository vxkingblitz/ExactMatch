import requests
from flask import current_app
from app.models import (
    db,
    User,
    TestArea,
    TestProfessionalRole,
    TestResume,
    TestVacancy,
)
from datetime import datetime, timedelta
from typing import Optional, Union


class HHService:
    def exchange_code_for_token(self, code: str):
        data = {
            'grant_type': 'authorization_code',
            'client_id': current_app.config.get('HH_CLIENT_ID'),
            'client_secret': current_app.config.get('HH_CLIENT_SECRET'),
            'code': code,
            'redirect_uri': current_app.config.get('HH_REDIRECT_URI'),
        }
        resp = requests.post('https://hh.ru/oauth/token', data=data)
        resp.raise_for_status()
        return resp.json()

    def refresh_token_for_user(self, user: User):
        if not user.refresh_token:
            raise RuntimeError('No refresh token for user')

        data = {
            'grant_type': 'refresh_token',
            'client_id': current_app.config.get('HH_CLIENT_ID'),
            'client_secret': current_app.config.get('HH_CLIENT_SECRET'),
            'refresh_token': user.refresh_token,
        }
        resp = requests.post('https://hh.ru/oauth/token', data=data)
        resp.raise_for_status()
        token_json = resp.json()

        user.access_token = token_json.get('access_token')
        user.refresh_token = token_json.get('refresh_token', user.refresh_token)
        expires_in = token_json.get('expires_in', 3600)
        user.expires_at = datetime.now() + timedelta(seconds=expires_in)
        db.session.add(user)
        db.session.commit()

        return user.access_token

    def ensure_valid_token(self, user: User):
        if user.expires_at and user.expires_at > datetime.now():
            return user.access_token
        return self.refresh_token_for_user(user)

    def __init__(self):
        self.base_url = "https://api.hh.ru"
        self.employer_id = current_app.config.get('HH_EMPLOYER_ID', '-')
        self.user_agent = current_app.config.get('USER_AGENT', '-')

    def _resolve_user(self, user_or_id: Optional[Union[int, User]]):
        if user_or_id is None:
            return None
        if isinstance(user_or_id, User):
            return user_or_id
        try:
            uid = int(user_or_id)
            return User.query.get(uid)
        except Exception:
            return None

    def _headers_for_user(self, user: Optional[User]):
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }
        if user:
            token = self.ensure_valid_token(user)
            headers['Authorization'] = f'Bearer {token}'
        else:
            cfg_token = current_app.config.get('HH_ACCESS_TOKEN', '')
            if cfg_token:
                headers['Authorization'] = f'Bearer {cfg_token}'
        return headers

    def _request(self, method: str, url: str, user: Optional[Union[int, User]] = None, **kwargs):
        user_obj = self._resolve_user(user)
        extra_headers = kwargs.pop('headers', {}) or {}
        base_headers = self._headers_for_user(user_obj)
        base_headers.update(extra_headers)

        try:
            resp = requests.request(method, url, headers=base_headers, **kwargs)

            if resp.status_code == 401 and user_obj:
                current_app.logger.info(f"401 from HH API for user {user_obj.id}, trying refresh_token...")
                try:
                    self.refresh_token_for_user(user_obj)
                    base_headers = self._headers_for_user(user_obj)
                    base_headers.update(extra_headers)
                    resp = requests.request(method, url, headers=base_headers, **kwargs)
                except Exception as e:
                    current_app.logger.exception(f"Failed to refresh token for user {user_obj.id}: {e}")

            resp.raise_for_status()
            return resp
        except requests.RequestException as e:
            current_app.logger.error(f"Request failed: {method} {url} -> {e}")
            raise

    def hh_api_request_for_user(self, user_or_id: Union[int, User], method: str, url: str, **kwargs):
        return self._request(method, url, user=user_or_id, **kwargs)

    def _get_test_vacancy(self, vacancy_id):
        return TestVacancy.query.filter_by(external_id=str(vacancy_id)).first()

    def get_vacancies(self, employer_id=None, user: Optional[Union[int, User]] = None):
        _ = employer_id, user
        return [v.to_list_item() for v in TestVacancy.query.order_by(TestVacancy.name).all()]

    def get_vacancy_info(self, vacancy_id, user: Optional[Union[int, User]] = None):
        _ = user
        vacancy = self._get_test_vacancy(vacancy_id)
        return vacancy.to_info_dict() if vacancy else {}

    def get_professional_roles(self, user: Optional[Union[int, User]] = None):
        _ = user
        roles = TestProfessionalRole.query.order_by(TestProfessionalRole.name).all()
        return [r.to_dict() for r in roles]

    def get_areas(self, user: Optional[Union[int, User]] = None):
        _ = user
        areas = TestArea.query.order_by(TestArea.name).all()
        return [a.to_dict() for a in areas]

    def get_collections(self, vacancy_id, user: Optional[Union[int, User]] = None):
        _ = user
        vacancy = self._get_test_vacancy(vacancy_id)
        if not vacancy:
            return []

        total = len(vacancy.responses)
        if total == 0:
            return []

        vacancy_key = vacancy.external_id
        return [
            {
                "id": f"collection-{vacancy_key}",
                "name": "Тестовые отклики",
                "url": f"mock://collections/{vacancy_key}",
                "total": total,
                "root_collection": True,
            }
        ]

    def get_responses_from_collection(self, collection_url, user: Optional[Union[int, User]] = None):
        _ = user
        prefix = "mock://collections/"
        if not collection_url.startswith(prefix):
            return []

        vacancy_key = collection_url.replace(prefix, "", 1)
        vacancy = self._get_test_vacancy(vacancy_key)
        if not vacancy:
            return []

        return [link.resume.to_api_dict() for link in vacancy.responses if link.resume]

    def get_responses(self, vacancy_id, user: Optional[Union[int, User]] = None):
        responses = []
        collections = self.get_collections(vacancy_id, user=user)

        for collection in collections:
            if collection["total"] > 0 and collection["url"]:
                responses.extend(self.get_responses_from_collection(collection["url"], user=user))

        return responses

    def view_resume(self, id, user: Optional[Union[int, User]] = None):
        _ = user
        resume = TestResume.query.filter_by(external_id=str(id)).first()
        return resume.to_api_dict() if resume else {}

    def search_resumes(self, params: dict, user: Optional[Union[int, User]] = None):
        _ = user
        all_resumes = [r.to_api_dict() for r in TestResume.query.all()]
        filtered = self._filter_test_resumes(all_resumes, params)
        per_page = int(params.get("per_page", len(filtered) or 10))
        page = int(params.get("page", 0))
        start = max(page, 0) * max(per_page, 1)
        end = start + max(per_page, 1)
        return filtered[start:end]

    def _filter_test_resumes(self, resumes: list, params: dict):
        text_terms = []
        for block in params.get("text_blocks", []):
            text = (block.get("text") or "").strip().lower()
            if text:
                text_terms.append(text)

        areas = {str(x) for x in params.get("area", []) if str(x).strip()}
        role_ids = {str(x) for x in params.get("professional_role", []) if str(x).strip()}
        salary_to = params.get("salary_to")
        salary_from = params.get("salary_from")

        role_map = {
            r.external_id: r.name.lower()
            for r in TestProfessionalRole.query.all()
        }
        area_map = {
            a.external_id: a.name.lower()
            for a in TestArea.query.all()
        }

        filtered = []
        for resume in resumes:
            text_blob = " ".join([
                str(resume.get("position", "")),
                str(resume.get("skills", "")),
                " ".join(resume.get("skill_set", [])),
                " ".join(resume.get("professional_roles", [])),
                str(resume.get("area", "")),
            ]).lower()

            if text_terms and not all(term in text_blob for term in text_terms):
                continue

            if areas:
                area_name = str(resume.get("area", "")).lower()
                if not any(area_map.get(aid, "") == area_name for aid in areas):
                    continue

            if role_ids:
                resume_roles = {r.lower() for r in resume.get("professional_roles", [])}
                expected_roles = {role_map.get(rid, "") for rid in role_ids}
                if not (resume_roles & expected_roles):
                    continue

            salary_amount = (resume.get("salary") or {}).get("amount", 0)
            salary_to_num = self._to_int(salary_to)
            salary_from_num = self._to_int(salary_from)
            if salary_to_num and salary_amount and salary_amount > salary_to_num:
                continue
            if salary_from_num and salary_amount and salary_amount < salary_from_num:
                continue

            filtered.append(resume)

        return filtered

    def _to_int(self, value):
        if value in (None, ""):
            return None
        try:
            return int(str(value).replace(" ", ""))
        except (TypeError, ValueError):
            return None

    def _prepare_search_params(self, params):
        api_params = []
        text_blocks = params.get('text_blocks', [])
        for block in text_blocks:
            text = block.get('text', '').strip()
            logic = block.get('text.logic', '').strip()
            field = block.get('text.field', '').strip()
            period = block.get('text.period', '').strip()

            if text:
                api_params.append(('text', text))
                api_params.append(('text.logic', logic))
                api_params.append(('text.field', field))
                api_params.append(('text.period', period))

        for key, value in params.items():
            if key == 'text_blocks':
                continue
            if value is None or value == '':
                continue
            if key in ['area', 'professional_role']:
                if isinstance(value, list):
                    for v in value:
                        api_params.append((key, str(v).strip()))
                else:
                    api_params.append((key, str(value).strip()))
            else:
                api_params.append((key, str(value).strip()))
        return api_params


hh_service = HHService()
