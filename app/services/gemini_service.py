import json
import random
import re
import time

import requests
from flask import current_app

# Ключевые слова для эвристики поиска по тестовой БД (professional_role.external_id)
_ROLE_KEYWORDS = {
    "1": ["python", "backend", "разработчик", "developer", "fastapi", "django", "программист"],
    "156": ["аналитик", "analyst", "sql", "bi", "data", "анализ"],
    "124": ["qa", "тест", "test", "pytest", "тестировщик"],
}


class GeminiService:
    def __init__(self):
        self.configure_gemini()

    def configure_gemini(self, api_key=None):
        if api_key is None:
            api_key = current_app.config.get("GROQ_API_KEY") or current_app.config.get("GEMINI_API_KEY")
        self.api_key = (api_key or "").strip()
        self.model_name = current_app.config.get(
            "GROQ_MODEL",
            "llama-3.1-8b-instant",
        )
        self.proxies = None
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"

    def _api_available(self):
        if not self.api_key:
            return False
        placeholder = {"groq-api-key", "your-groq-api-key", "changeme", "gemini-api-key"}
        return self.api_key.lower() not in placeholder

    def make_gemini_request(self, prompt, model_name=None):
        if not self._api_available():
            current_app.logger.error("Groq API key не задан — используется локальная эвристика")
            return None

        model = model_name or self.model_name
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Ты HR-аналитик. Отвечай только валидным JSON без markdown и пояснений."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 2000,
            "response_format": {"type": "json_object"},
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(
                self.base_url,
                json=payload,
                headers=headers,
                proxies=self.proxies,
                timeout=120,
            )

            if response.status_code == 200:
                data = response.json()
                if "choices" in data and data["choices"]:
                    return data["choices"][0]["message"]["content"].strip()
                current_app.logger.error(f"Unexpected Groq response format: {data}")
                return None

            current_app.logger.error(
                f"Groq API error {response.status_code}: {response.text}"
            )
            return None

        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"Groq request failed: {e}")
            return None
        except Exception as e:
            current_app.logger.error(f"Unexpected Groq error: {e}")
            return None

    def _resume_text_blob(self, resume: dict) -> str:
        skill_set = resume.get("skill_set") or []
        if isinstance(skill_set, list):
            skills_joined = " ".join(str(s) for s in skill_set)
        else:
            skills_joined = str(skill_set)

        roles = resume.get("professional_roles") or []
        if isinstance(roles, list):
            roles_joined = " ".join(str(r) for r in roles)
        else:
            roles_joined = str(roles)

        parts = [
            str(resume.get("position", "")),
            str(resume.get("skills", "")),
            skills_joined,
            roles_joined,
            str(resume.get("area", "")),
        ]
        for exp in resume.get("experience") or []:
            if isinstance(exp, dict):
                parts.extend([
                    str(exp.get("company", "")),
                    str(exp.get("position", "")),
                    str(exp.get("description", "")),
                    str(exp.get("duration", "")),
                ])
            else:
                parts.append(str(exp))
        return " ".join(parts).lower()

    def format_resume(self, resume):
        exp_text = []
        for exp in resume.get("experience") or []:
            if isinstance(exp, dict):
                company = exp.get("company") or "—"
                position = exp.get("position") or "—"
                duration = exp.get("duration")
                start = exp.get("start") or ""
                end = exp.get("end") or "по настоящее время"
                description = (exp.get("description") or "").strip()
                if duration:
                    period = str(duration)
                elif start:
                    period = f"{start} — {end}"
                else:
                    period = "—"
                exp_text.append(
                    f"Компания: {company}\n"
                    f"Должность: {position}\n"
                    f"Период: {period}\n"
                    f"Описание: {description or '—'}\n"
                )
            else:
                exp_text.append(str(exp))
        exp_jobs_str = "\n".join(exp_text) if exp_text else "Нет опыта"

        education = resume.get("education") or {}
        primary_edu = education.get("primary") or []
        edu_list = []
        for edu in primary_edu:
            if isinstance(edu, dict):
                name = edu.get("name") or ""
                faculty = edu.get("organization") or ""
                result = edu.get("result") or ""
                year = edu.get("year") or ""
                edu_list.append(
                    f"Учебное заведение: {name}, Факультет: {faculty}, "
                    f"Диплом/специализация: {result}, Год окончания: {year}"
                )
            else:
                edu_list.append(str(edu))
        edu_list_str = "\n".join(edu_list) if edu_list else "Образование не указано"

        salary = resume.get("salary")
        salary_amount = "не указано"
        salary_currency = "руб."
        if isinstance(salary, dict):
            salary_amount = salary.get("amount") if salary.get("amount") is not None else "не указано"
            salary_currency = salary.get("currency") or "руб."
        elif salary:
            salary_amount = str(salary)

        skills = (resume.get("skills") or "").strip()
        skill_set = resume.get("skill_set") or []
        if isinstance(skill_set, list) and skill_set:
            skills_extra = ", ".join(str(s) for s in skill_set)
            skills = f"{skills}\nНавыки (список): {skills_extra}" if skills else skills_extra
        if not skills:
            skills = "Навыки не указаны"

        total_months = (resume.get("total_experience") or {}).get("months", "—")
        employment_form = ", ".join(resume.get("employment_form") or [])
        work_format = ", ".join(resume.get("work_format") or [])
        prof_roles = resume.get("professional_roles") or []
        if isinstance(prof_roles, list):
            prof_roles_str = ", ".join(str(r) for r in prof_roles)
        else:
            prof_roles_str = str(prof_roles)

        return f"""
ID резюме: {resume.get('resume_id', '—')}
Имя: {resume.get('name', 'скрыто')}
Возраст: {resume.get('age', 'не указан')}
Пол: {resume.get('gender', 'не указан')}
Позиция: {resume.get('position', '—')}
Местоположение: {resume.get('area', '—')}
Проф. роли: {prof_roles_str or '—'}
Общий опыт работы (мес.): {total_months}
Опыт работы:
{exp_jobs_str}
Образование:
{edu_list_str}
Навыки:
{skills}
Желаемая зарплата: {salary_amount} {salary_currency}
Формат занятости: {employment_form or '—'}
Формат работы: {work_format or '—'}
"""

    def format_vacancy(self, vacancy: dict) -> str:
        key_skills = vacancy.get("key_skills") or []
        if key_skills and isinstance(key_skills[0], dict):
            skills_str = ", ".join(ks.get("name", "") for ks in key_skills)
        else:
            skills_str = ", ".join(str(ks) for ks in key_skills)

        prof_roles = vacancy.get("professional_roles") or []
        if prof_roles and isinstance(prof_roles[0], dict):
            roles_str = ", ".join(pr.get("name", "") for pr in prof_roles)
        else:
            roles_str = ", ".join(str(pr) for pr in prof_roles)

        work_format = vacancy.get("work_format") or []
        if work_format and isinstance(work_format[0], dict):
            wf_str = ", ".join(wf.get("name", "") for wf in work_format)
        else:
            wf_str = ", ".join(str(wf) for wf in work_format)

        experience = vacancy.get("experience") or {}
        if isinstance(experience, dict):
            exp_name = experience.get("name", "—")
        else:
            exp_name = str(experience)

        employment = vacancy.get("employment") or {}
        schedule = vacancy.get("schedule") or {}

        return f"""
Название: {vacancy.get('name', '—')}
Описание: {vacancy.get('description', '—')}
Опыт: {exp_name}
Занятость: {employment.get('name', '—') if isinstance(employment, dict) else employment}
График: {schedule.get('name', '—') if isinstance(schedule, dict) else schedule}
Формат: {wf_str}
Специализация: {roles_str}
Ключевые навыки: {skills_str}
"""

    def _clean_json_text(self, text: str) -> str:
        if not text:
            return ""
        cleaned = text.strip()
        cleaned = re.sub(r"```\s*json\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("```", "")
        cleaned = re.sub(
            r"^\s*(json\s*:|ответ\s*:|response\s*:)",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        return cleaned.strip()

    def safe_json_parse(self, text, batch_size):
        if not text:
            return [{"score": 0, "comment": "Пустой ответ от API"} for _ in range(batch_size)]

        cleaned = self._clean_json_text(text)
        parsed = None

        try:
            parsed = json.loads(cleaned)
        except Exception:
            parsed = None

        if parsed is None:
            for pattern in (r"\[[\s\S]*\]", r"\{[\s\S]*\}"):
                m = re.search(pattern, cleaned)
                if m:
                    try:
                        parsed = json.loads(m.group(0))
                        break
                    except Exception:
                        parsed = None

        if isinstance(parsed, dict):
            if "results" in parsed and isinstance(parsed["results"], list):
                parsed = parsed["results"]
            elif "candidates" in parsed and isinstance(parsed["candidates"], list):
                parsed = parsed["candidates"]
            else:
                parsed = [parsed]

        if not isinstance(parsed, list):
            return [{"score": 0, "comment": "Ошибка анализа: невалидный JSON"} for _ in range(batch_size)]

        if len(parsed) < batch_size:
            parsed.extend(
                [{"score": 0, "comment": "Ошибка анализа: неполный ответ"}]
                * (batch_size - len(parsed))
            )
        if len(parsed) > batch_size:
            parsed = parsed[:batch_size]

        out = []
        for item in parsed:
            if isinstance(item, dict):
                score = item.get("score", 0)
                try:
                    score = max(0, min(10, int(float(score))))
                except (TypeError, ValueError):
                    score = 0
                out.append({
                    "score": score,
                    "comment": str(item.get("comment", "")),
                })
            else:
                out.append({"score": 0, "comment": "Ошибка анализа: неверный формат элемента"})
        return out

    def _extract_keywords(self, text: str, limit=5):
        if not text:
            return []
        tokens = re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9+#.]+", text.lower())
        stop = {
            "и", "в", "на", "с", "по", "для", "от", "до", "the", "a", "an", "or", "and",
            "что", "как", "при", "это", "или", "не", "из", "о", "об", "у", "к", "же",
            "нужно", "нужен", "нужна", "требуется", "опыт", "работа", "работы", "год", "лет",
        }
        seen = set()
        keywords = []
        for token in tokens:
            if len(token) < 3 or token in stop or token in seen:
                continue
            seen.add(token)
            keywords.append(token)
            if len(keywords) >= limit:
                break
        return keywords

    def _heuristic_score(self, resume: dict, context_text: str, label: str = "вакансии") -> dict:
        blob = self._resume_text_blob(resume)
        keywords = self._extract_keywords(context_text, limit=12)
        if not keywords:
            return {"score": 5, "comment": f"Базовая оценка (без Groq): недостаточно текста {label}."}

        matched = [kw for kw in keywords if kw in blob]
        ratio = len(matched) / len(keywords)
        score = max(1, min(10, round(ratio * 10)))

        if matched:
            comment = (
                f"Локальная оценка (тестовые данные): совпадения — {', '.join(matched[:6])}. "
                f"Соответствие {label}: {score}/10."
            )
        else:
            comment = (
                f"Локальная оценка (тестовые данные): слабое совпадение с требованиями {label}. "
                f"Оценка: {score}/10."
            )
        return {"score": score, "comment": comment}

    def _heuristic_evaluate_batch(self, batch, context_text):
        return [self._heuristic_score(r, context_text) for r in batch]

    def evaluate(self, resumes, prompt_builder, batch_size=5, delay_range=(1, 2), context_text=""):
        results = []
        if not resumes:
            return results

        batch_size = min(batch_size, len(resumes))
        use_api = self._api_available()

        for i in range(0, len(resumes), batch_size):
            batch = resumes[i : i + batch_size]
            batch_text = "\n\n---\n\n".join(self.format_resume(r) for r in batch)
            prompt = prompt_builder(batch_text)

            try:
                response_text = self.make_gemini_request(prompt) if use_api else None
                if response_text:
                    batch_results = self.safe_json_parse(response_text, len(batch))
                else:
                    batch_results = self._heuristic_evaluate_batch(batch, context_text)
                results.extend(batch_results)
            except Exception as e:
                current_app.logger.error(f"Ошибка в evaluate: {e}")
                results.extend(self._heuristic_evaluate_batch(batch, context_text))

            if use_api and i + batch_size < len(resumes):
                time.sleep(random.uniform(*delay_range))

        return results

    def build_resume_prompt(self, batch_text, job_description, specialization, salary_to):
        _ = salary_to
        return f"""Ты HR-аналитик. Оцени кандидатов из тестовой базы резюме по соответствию вакансии.
Специализация: {specialization or 'не указана'}

Требования к вакансии:
{job_description}

Резюме кандидатов:
{batch_text}

Верни JSON-объект с полем "results" — массив объектов (по одному на каждое резюме в том же порядке):
{{"results": [{{"score": 0-10, "comment": "краткое обоснование"}}, ...]}}
Только JSON, без markdown."""

    def build_response_prompt(self, batch_text, vacancy, job_description, vacancy_name):
        vacancy_text = self.format_vacancy(vacancy)
        return f"""Ты HR-аналитик. Оцени отклики кандидатов из тестовой базы по соответствию вакансии «{vacancy_name}».

Данные вакансии:
{vacancy_text}

Дополнительные уточнения HR:
{job_description}

Резюме кандидатов:
{batch_text}

Верни JSON-объект с полем "results" — массив объектов (по одному на каждое резюме в том же порядке):
{{"results": [{{"score": 0-10, "comment": "краткое обоснование"}}, ...]}}
Только JSON, без markdown."""

    def evaluate_resumes(self, resumes, job_description, specialization, salary_to, batch_size=5):
        context = f"{specialization}\n{job_description}"
        return self.evaluate(
            resumes,
            lambda bt: self.build_resume_prompt(bt, job_description, specialization, salary_to),
            batch_size=batch_size,
            context_text=context,
        )

    def evaluate_responses(self, resumes, vacancy, job_description, vacancy_name, batch_size=5):
        vacancy_text = self.format_vacancy(vacancy)
        context = f"{vacancy_name}\n{vacancy_text}\n{job_description}"
        return self.evaluate(
            resumes,
            lambda bt: self.build_response_prompt(bt, vacancy, job_description, vacancy_name),
            batch_size=batch_size,
            context_text=context,
        )

    def parse_json_object(self, text: str) -> dict:
        if not text:
            return {}

        cleaned = self._clean_json_text(text)
        try:
            data = json.loads(cleaned)
            if isinstance(data, list) and data:
                return data[0] if isinstance(data[0], dict) else {}
            if isinstance(data, dict):
                return data
        except Exception:
            pass

        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                data = json.loads(match.group(0))
                if isinstance(data, dict):
                    return data
            except Exception as e:
                current_app.logger.error(f"Ошибка парсинга JSON smart_search: {e}")
        return {}

    def _normalize_smart_search_params(self, raw: dict) -> dict:
        if not isinstance(raw, dict):
            return {}

        params = {"per_page": 10, "page": 0}

        text_blocks = raw.get("text_blocks")
        if isinstance(text_blocks, list):
            normalized_blocks = []
            for block in text_blocks:
                if not isinstance(block, dict):
                    continue
                text = (block.get("text") or "").strip()
                if text:
                    normalized_blocks.append({
                        "text": text,
                        "text.logic": block.get("text.logic") or "all",
                        "text.field": block.get("text.field") or "everywhere",
                        "text.period": block.get("text.period") or "",
                    })
            if normalized_blocks:
                params["text_blocks"] = normalized_blocks

        for key in ("area", "professional_role"):
            value = raw.get(key)
            if value is None:
                continue
            if isinstance(value, list):
                params[key] = [str(v).strip() for v in value if str(v).strip()]
            elif str(value).strip():
                params[key] = [str(value).strip()]

        for key in ("salary_from", "salary_to"):
            if raw.get(key) not in (None, ""):
                params[key] = raw[key]

        if raw.get("per_page"):
            try:
                params["per_page"] = int(raw["per_page"])
            except (TypeError, ValueError):
                pass

        return params

    def _heuristic_smart_search(self, job_description: str) -> dict:
        text = (job_description or "").lower()
        keywords = self._extract_keywords(job_description, limit=4)

        text_blocks = []
        for kw in keywords:
            text_blocks.append({
                "text": kw,
                "text.logic": "all",
                "text.field": "everywhere",
                "text.period": "",
            })

        role_ids = []
        for role_id, words in _ROLE_KEYWORDS.items():
            if any(w in text for w in words):
                role_ids.append(role_id)

        params = {"text_blocks": text_blocks, "per_page": 10, "page": 0}
        if role_ids:
            params["professional_role"] = role_ids

        salary_match = re.search(r"(\d[\d\s]{4,})", job_description or "")
        if salary_match:
            try:
                params["salary_to"] = int(salary_match.group(1).replace(" ", ""))
            except ValueError:
                pass

        return params

    def build_smart_search(self, job_description):
        if not job_description:
            return {}

        if not self._api_available():
            current_app.logger.info("Groq недоступен — эвристический поиск по тестовой БД")
            return self._heuristic_smart_search(job_description)

        prompt = f"""Ты HR-аналитик. По описанию вакансии составь параметры поиска по ЛОКАЛЬНОЙ тестовой базе резюме
(не API HeadHunter). Доступные professional_role.id: 1 (разработчик), 124 (тестировщик), 156 (аналитик).
Доступные area.id: 1 (Москва), 2 (Санкт-Петербург), 88 (Казань), 3 (Екатеринбург).

Описание вакансии:
{job_description}

Верни JSON-объект:
{{
  "text_blocks": [
    {{"text": "ключевое слово", "text.logic": "all", "text.field": "everywhere", "text.period": ""}}
  ],
  "professional_role": ["1"],
  "area": ["1"],
  "salary_to": 250000,
  "per_page": 10
}}
Используй только релевантные поля. Только JSON."""

        try:
            response_text = self.make_gemini_request(prompt)
            if response_text:
                parsed = self.parse_json_object(response_text)
                normalized = self._normalize_smart_search_params(parsed)
                if normalized.get("text_blocks") or normalized.get("professional_role"):
                    return normalized
                current_app.logger.warning("Groq вернул пустые параметры — fallback на эвристику")
        except Exception as e:
            current_app.logger.error(f"Ошибка build_smart_search (Groq): {e}")

        return self._heuristic_smart_search(job_description)


gemini_service = GeminiService()
