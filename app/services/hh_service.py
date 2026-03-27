import requests
from flask import current_app
from app.models import db, User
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
        self.user_agent = current_app.config.get('USER_AGENT', '-') #TODO:Указывается с карточки приложения на hh. 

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

    def get_vacancies(self, employer_id=None, user: Optional[Union[int, User]] = None):
        if employer_id is None:
            employer_id = self.employer_id

        url = f"{self.base_url}/employers/{employer_id}/vacancies/active"
        vacancies, page = [], 0

        while True:
            try:
                resp = self._request('GET', url, user=user, params={"page": page, "per_page": 50, "all_accessible": "true"})
                data = resp.json()
                vacancies.extend(data.get("items", []))

                if page >= data.get("pages", 0) - 1:
                    break
                page += 1

            except Exception as e:
                current_app.logger.error(f"Ошибка при получении вакансий: {e}")
                break

        return vacancies

    def get_vacancy_info(self, vacancy_id, user: Optional[Union[int, User]] = None):
        url = f"{self.base_url}/vacancies/{vacancy_id}"

        try:
            resp = self._request('GET', url, user=user)
            data = resp.json()

            information = {
                "name": data.get("name"),
                "description": data.get("description"),
                "experience": data.get("experience", {}),
                "salary": data.get("salary"),
                "professional_roles": data.get("professional_roles", []),
                "schedule": data.get("schedule", {}),
                "employment": data.get("employment", {}),
                "work_schedule_by_days": data.get("work_schedule_by_days", []),
                "work_format": data.get("work_format", []),
                "working_hours": data.get("working_hours", []),
                "key_skills": data.get("key_skills", [])
            }

            return information

        except Exception as e:
            current_app.logger.error(f"Ошибка при получении информации о вакансии {vacancy_id}: {e}")
            return {}

    def get_professional_roles(self, user: Optional[Union[int, User]] = None):
        try:
            resp = self._request('GET', f"{self.base_url}/professional_roles", user=user)
            roles_data = resp.json()

            all_roles = []
            for category in roles_data.get('categories', []):
                for role in category.get('roles', []):
                    all_roles.append({
                        "id": role['id'],
                        "name": role['name'],
                        "category": category['name']
                    })

            all_roles.sort(key=lambda x: x['name'])
            return all_roles

        except Exception as e:
            current_app.logger.error(f"Ошибка при получении профессиональных ролей: {e}")
            return [
                {"id": "96", "name": "Инженер", "category": "Производство"},
                {"id": "1", "name": "Программист", "category": "IT"},
                {"id": "2", "name": "Дизайнер", "category": "Творчество"},
                {"id": "3", "name": "Менеджер", "category": "Управление"},
                {"id": "4", "name": "Аналитик", "category": "Аналитика"},
                {"id": "5", "name": "Тестировщик", "category": "IT"},
                {"id": "6", "name": "Маркетолог", "category": "Маркетинг"},
                {"id": "7", "name": "Бухгалтер", "category": "Финансы"},
                {"id": "8", "name": "Юрист", "category": "Юриспруденция"}
            ]

    def get_areas(self, user: Optional[Union[int, User]] = None):
        try:
            resp = self._request('GET', f"{self.base_url}/areas", user=user)
            areas_data = resp.json()

            russia = next((country for country in areas_data if country["name"] == "Россия"), None)
            if not russia:
                return self._get_fallback_areas()

            def extract_main_areas(areas_list, level=0):
                result = []
                for area in areas_list:
                    if level == 0:
                        result.append({
                            "id": area["id"],
                            "name": area["name"],
                            "type": "region"
                        })
                        if area.get("areas"):
                            for subarea in area["areas"]:
                                if ("город" in subarea["name"].lower() or
                                    subarea["name"] in ["Москва", "Санкт-Петербург"]):
                                    result.append({
                                        "id": subarea["id"],
                                        "name": subarea["name"],
                                        "type": "city",
                                        "region": area["name"]
                                    })
                return result

            main_areas = extract_main_areas(russia["areas"])

            popular_cities = [
                {"id": "1", "name": "Москва", "type": "city"},
                {"id": "2", "name": "Санкт-Петербург", "type": "city"},
                {"id": "3", "name": "Екатеринбург", "type": "city"},
                {"id": "4", "name": "Новосибирск", "type": "city"},
                {"id": "66", "name": "Нижний Новгород", "type": "city"},
                {"id": "76", "name": "Ростов-на-Дону", "type": "city"},
                {"id": "88", "name": "Казань", "type": "city"},
                {"id": "104", "name": "Челябинск", "type": "city"},
                {"id": "99", "name": "Самара", "type": "city"},
                {"id": "95", "name": "Уфа", "type": "city"},
                {"id": "113", "name": "Россия", "type": "country"}
            ]

            all_areas = popular_cities + main_areas

            seen = set()
            unique_areas = []
            for area in all_areas:
                if area["id"] not in seen:
                    seen.add(area["id"])
                    unique_areas.append(area)

            unique_areas.sort(key=lambda x: x["name"])

            return unique_areas

        except Exception as e:
            current_app.logger.error(f"Ошибка при получении регионов: {e}")
            return self._get_fallback_areas()

    def _get_fallback_areas(self):
        return [
            {"id": "1", "name": "Москва", "type": "city"},
            {"id": "2", "name": "Санкт-Петербург", "type": "city"},
            {"id": "3", "name": "Екатеринбург", "type": "city"},
            {"id": "4", "name": "Новосибирск", "type": "city"},
            {"id": "66", "name": "Нижний Новгород", "type": "city"},
            {"id": "76", "name": "Ростов-на-Дону", "type": "city"},
            {"id": "88", "name": "Казань", "type": "city"},
            {"id": "104", "name": "Челябинск", "type": "city"},
            {"id": "99", "name": "Самара", "type": "city"},
            {"id": "95", "name": "Уфа", "type": "city"},
            {"id": "113", "name": "Россия", "type": "country"}
        ]

    def get_collections(self, vacancy_id, user: Optional[Union[int, User]] = None):
        url = f"{self.base_url}/negotiations"

        try:
            resp = self._request('GET', url, user=user, params={"vacancy_id": vacancy_id, "status": "active"})
            collections = []
            for collection in resp.json().get("collections", []):
                if collection["id"] in ["response", "consider"]:
                    for sub in collection.get("sub_collections", []):
                        collections.append({
                            "id": sub.get("id"),
                            "name": sub.get("name"),
                            "url": sub.get("url"),
                            "total": sub.get("counters", {}).get("total", 0),
                            "root_collection": sub.get("root_collection", False)
                        })
            return collections

        except Exception as e:
            current_app.logger.error(f"Ошибка при получении коллекций для вакансии {vacancy_id}: {e}")
            return []

    def get_responses_from_collection(self, collection_url, user: Optional[Union[int, User]] = None):
        responses, page = [], 0

        while True:
            try:
                resp = self._request('GET', collection_url, user=user, params={"page": page, "per_page": 50})
                data = resp.json()
                for item in data.get("items", []):
                    resume = item.get("resume", {})
                    if resume:
                        responses.append(self.view_resume(resume.get("id"), user=user))

                if page >= data.get("pages", 0) - 1:
                    break
                page += 1

            except Exception as e:
                current_app.logger.error(f"Ошибка при получении откликов из коллекции: {e}")
                break

        return responses

    def get_responses(self, vacancy_id, user: Optional[Union[int, User]] = None):
        responses = []
        collections = self.get_collections(vacancy_id, user=user)

        for collection in collections:
            if collection["total"] > 0 and collection["url"]:
                responses.extend(self.get_responses_from_collection(collection["url"], user=user))

        return responses
        

    def view_resume(self, id, user: Optional[Union[int, User]] = None):
        url = f"{self.base_url}/resumes/{id}"
        resumes = {}

        try:
            resp = self._request('GET', url, user=user)
            data = resp.json()

            resumes = {
                "resume_id": data.get("id"),
                "resume_url": data.get("alternate_url"),
                "name": f"{data.get('first_name', 'Имя')} {data.get('last_name', 'скрыто')}",
                "age": data.get("age", "Не указан"),
                "area": data.get("area", {}).get("name", "Не указано"),
                "position": data.get("title", "None"),
                "gender": data.get("gender", {}).get("name", "Не указан"),
                "salary": data.get("salary", {}),
                "total_experience": data.get("total_experience"),
                "experience": data.get("experience", []),
                "education": data.get("education", {}),
                "employment_form": [employment.get("name") for employment in data.get("employment_form", [])],
                "work_format": [ work.get("name") for work in data.get("work_format", [])],
                "skills": data.get("skills", "Не указаны"),
                "schedule": data.get("schedule", {}).get("name", "Не указано"),
                "skill_set": [skill for skill in data.get("key_skills", [])],
                "professional_roles": [role.get("name") for role in data.get("professional_roles", [])],                     
            }

            return resumes

        except Exception as e:
            current_app.logger.error(f"Ошибка при просмотре резюме: {e}")
            return {}

    def search_resumes(self, params: dict, user: Optional[Union[int, User]] = None):
        url = f"{self.base_url}/resumes"
        all_resumes = []

        api_params = self._prepare_search_params(params)
        try:
            resp = self._request('GET', url, user=user, params=api_params)
            data = resp.json()
            items = data.get("items", [])
            for item in items:
                resume_id = item.get("id")
                if resume_id:
                    full_resume = self.view_resume(resume_id, user=user)
                    if full_resume:
                        all_resumes.append(full_resume)

        except Exception as e:
            current_app.logger.warning(f"Ошибка при поиске резюме: {e}")

        return all_resumes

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
