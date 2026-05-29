import json
import random
import re
import time
from typing import Optional

import requests
from flask import current_app

# Ключевые слова для эвристики поиска по тестовой БД (professional_role.external_id)
_ROLE_KEYWORDS = {
    "1": ["python", "backend", "разработчик", "developer", "fastapi", "django", "программист"],
    "10": ["frontend", "react", "vue", "angular", "typescript", "верстка", "javascript"],
    "156": ["аналитик", "analyst", "sql", "bi", "data", "анализ"],
    "124": ["qa", "тест", "test", "pytest", "тестировщик"],
    "73": ["дизайн", "design", "figma", "ux", "ui", "графический"],
    "3": ["product", "продукт", "product manager", "pm", "roadmap", "backlog"],
    "6": ["маркетинг", "marketing", "smm", "seo", "реклама", "performance"],
    "7": ["бухгалтер", "1с", "учет", "налог", "финанс", "бухгалтерия"],
    "8": ["юрист", "legal", "договор", "право", "юрисконсульт"],
    "96": ["инженер", "конструктор", "пто", "производство", "чертеж"],
    "165": ["devops", "kubernetes", "terraform", "ci/cd", "sre", "docker"],
    "121": ["сисадмин", "администратор", "linux", "windows server", "сеть"],
    "150": ["hr", "рекрутер", "подбор", "кадры", "recruitment"],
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
        self.request_token_budget = int(
            current_app.config.get("GROQ_REQUEST_TOKEN_BUDGET", 5500)
        )
        self.max_output_tokens = int(
            current_app.config.get("GROQ_MAX_OUTPUT_TOKENS", 900)
        )
        self.eval_batch_size = int(current_app.config.get("GROQ_EVAL_BATCH_SIZE", 1))
        self.request_delay_sec = float(
            current_app.config.get("GROQ_REQUEST_DELAY_SEC", 2.5)
        )
        self.proxies = None
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        if not text:
            return 0
        return max(1, len(text) // 3)

    @staticmethod
    def _truncate_text(text: str, max_chars: int) -> str:
        if not text or len(text) <= max_chars:
            return text or ""
        return text[: max_chars - 3].rstrip() + "..."

    def _api_available(self):
        if not self.api_key:
            return False
        placeholder = {"groq-api-key", "your-groq-api-key", "changeme", "gemini-api-key"}
        return self.api_key.lower() not in placeholder

    def _fit_prompt_to_budget(self, prompt: str, output_tokens: Optional[int] = None) -> str:
        output_tokens = output_tokens or self.max_output_tokens
        reserve = 80
        input_budget_tokens = self.request_token_budget - output_tokens - reserve
        estimated = self._estimate_tokens(prompt)
        if estimated <= input_budget_tokens:
            return prompt

        max_chars = max(500, input_budget_tokens * 3)
        fitted = self._truncate_text(prompt, max_chars)
        current_app.logger.warning(
            "Промпт урезан под лимит Groq: ~%s → ~%s токенов",
            estimated,
            self._estimate_tokens(fitted),
        )
        return fitted

    def make_gemini_request(self, prompt, model_name=None, max_output_tokens: Optional[int] = None):
        if not self._api_available():
            current_app.logger.warning("Groq API key не задан — используется локальная эвристика")
            return None

        model = model_name or self.model_name
        output_tokens = max_output_tokens or self.max_output_tokens
        prompt = self._fit_prompt_to_budget(prompt, output_tokens)

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "HR-аналитик. Только валидный JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": output_tokens,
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
                industry = exp.get("industry")
                if isinstance(industry, dict):
                    industry = industry.get("name", "")
                parts.extend([
                    str(exp.get("company", "")),
                    str(exp.get("position", "")),
                    str(exp.get("description", "")),
                    str(exp.get("duration", "")),
                    str(industry or ""),
                    str(exp.get("location", "")),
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
                industry = exp.get("industry")
                if isinstance(industry, dict):
                    industry = industry.get("name", "—")
                location = exp.get("location") or (
                    (exp.get("area") or {}).get("name") if isinstance(exp.get("area"), dict) else exp.get("area")
                ) or "—"
                exp_text.append(
                    f"Компания: {company}\n"
                    f"Должность: {position}\n"
                    f"Период: {period}\n"
                    f"Отрасль: {industry or '—'}\n"
                    f"Локация: {location}\n"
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
                    f"Учебное заведение: {name or '—'}, Факультет: {faculty or '—'}, "
                    f"Специализация: {result or '—'}, Год окончания: {year or '—'}"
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

    def format_resume_compact(self, resume, max_chars=750):
        exp_parts = []
        for exp in (resume.get("experience") or [])[:3]:
            if isinstance(exp, dict):
                industry = exp.get("industry")
                if isinstance(industry, dict):
                    industry = industry.get("name", "")
                location = exp.get("location") or "—"
                exp_parts.append(
                    f"{exp.get('position', '—')} @ {exp.get('company', '—')} "
                    f"({exp.get('duration') or '—'}), {industry or '—'}, {location}: "
                    f"{self._truncate_text((exp.get('description') or ''), 100)}"
                )
            else:
                exp_parts.append(str(exp)[:150])
        exp_str = "; ".join(exp_parts) if exp_parts else "нет"

        skill_set = resume.get("skill_set") or []
        skills = (resume.get("skills") or "").strip()
        if isinstance(skill_set, list) and skill_set:
            skills = f"{skills}, {', '.join(str(s) for s in skill_set[:12])}".strip(", ")

        salary = resume.get("salary") or {}
        salary_str = salary.get("amount", "—") if isinstance(salary, dict) else salary
        months = (resume.get("total_experience") or {}).get("months", "—")
        roles = resume.get("professional_roles") or []
        roles_str = ", ".join(str(r) for r in roles[:3]) if isinstance(roles, list) else str(roles)

        text = (
            f"ID:{resume.get('resume_id', '—')}|"
            f"{resume.get('name', '—')}, {resume.get('age', '—')} лет, {resume.get('area', '—')}|"
            f"Позиция: {resume.get('position', '—')}|"
            f"Опыт {months} мес.|Роли: {roles_str}|"
            f"Опыт: {exp_str}|"
            f"Навыки: {self._truncate_text(skills, 200)}|"
            f"ЗП: {salary_str}"
        )
        return self._truncate_text(text, max_chars)

    def format_vacancy_compact(self, vacancy: dict, max_desc_chars=1000) -> str:
        key_skills = vacancy.get("key_skills") or []
        if key_skills and isinstance(key_skills[0], dict):
            skills_str = ", ".join(ks.get("name", "") for ks in key_skills[:10])
        else:
            skills_str = ", ".join(str(ks) for ks in key_skills[:10])

        desc = self._truncate_text(vacancy.get("description") or "—", max_desc_chars)
        experience = vacancy.get("experience") or {}
        exp_name = experience.get("name", "—") if isinstance(experience, dict) else str(experience)

        return (
            f"Вакансия: {vacancy.get('name', '—')}|"
            f"Опыт: {exp_name}|Навыки: {skills_str}|"
            f"Описание: {desc}"
        )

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
                    "comment": self._strip_score_from_comment(str(item.get("comment", ""))),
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

    def _strip_score_from_comment(self, comment: str) -> str:
        """Убирает числовую оценку из текста комментария — она хранится только в score."""
        if not comment:
            return comment
        text = comment.strip()
        patterns = [
            r"(?:\s|^)Финальный\s+балл\s+[\d.,]+\s*(?:/\s*10)?[^.]*\.?",
            r"(?:\s|^)Итог(?:овая\s+оценка)?\s+[\d.,]+\s*/\s*10\s*[—\-–:]?\s*",
            r"(?:\s|^)Оценка\s+[\d.,]+\s*/\s*10\s*\.?\s*",
            r"(?:\s|^)Балл\s+[\d.,]+\s*/\s*10[^.]*\.?",
            r"\([\d.,]+\s*/\s*10\)",
        ]
        for pattern in patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s{2,}", " ", text).strip()
        text = re.sub(r"\.\.+", ".", text)
        text = re.sub(r"\s+([,.])", r"\1", text)
        return text.strip()

    def _heuristic_score(
        self,
        resume: dict,
        context_text: str,
        job_description: str = "",
        specialization: str = "",
        label: str = "вакансии",
    ) -> dict:
        
        blob = self._resume_text_blob(resume)
        search_text = "\n".join(filter(None, [context_text, job_description, specialization]))
        keywords = self._extract_keywords(search_text, limit=16)
        if not keywords:
            return {"score": 5, "comment": f"Базовая оценка: недостаточно текста {label}."}

        matched = [kw for kw in keywords if kw in blob]
        ratio = len(matched) / len(keywords)

        if ratio >= 0.82:
            score = 9
        elif ratio >= 0.68:
            score = 8
        elif ratio >= 0.52:
            score = 7
        elif ratio >= 0.38:
            score = 6
        elif ratio >= 0.24:
            score = 5
        elif ratio >= 0.12:
            score = 4
        else:
            score = 3

        position = (resume.get("position") or "").lower()
        skill_set = resume.get("skill_set") or []
        skill_blob = " ".join(str(s) for s in skill_set).lower() if isinstance(skill_set, list) else ""
        months = (resume.get("total_experience") or {}).get("months") or 0
        try:
            months = int(months)
        except (TypeError, ValueError):
            months = 0
        
        ctx_lower = search_text.lower()
        needs_python = any(k in ctx_lower for k in ("python", "fastapi", "django", "backend"))
        needs_sql = any(k in ctx_lower for k in ("sql", "postgresql", "аналитик", "analyst", "bi"))
        needs_qa = any(k in ctx_lower for k in ("qa", "тест", "pytest", "postman"))

        has_python = "python" in blob or "python" in skill_blob
        has_java_only = "java" in blob and not has_python
        is_devops = any(k in position for k in ("devops", "sre", "platform")) or "kubernetes" in blob
        is_support = "support" in position or "helpdesk" in blob

        if needs_python:
            if has_java_only:
                score = min(score, 4)
            if is_devops and not has_python:
                score = min(score, 5)
            if months < 18 and any(k in ctx_lower for k in ("senior", "от 2", "2 года", "2+")):
                score = min(score, 6)
            if months < 12:
                score = min(score, 5)
        
        if needs_sql and not any(k in blob for k in ("sql", "postgresql", "clickhouse", "bigquery")):
            score = min(score, 4)

        if needs_qa and is_support:
            score = min(score, 3)

        if ratio < 0.15:
            score = min(score, 3)

        score = max(1, min(10, score))
        skills = resume.get("skills", "—")
        gaps = [kw for kw in keywords if kw not in blob][:6]
        if score >= 8:
            verdict = "сильный кандидат, рекомендуется интервью"
        elif score >= 6:
            verdict = "умеренное соответствие, уточнить пробелы на скрининге"
        elif score >= 4:
            verdict = "слабое соответствие, в резерв или отказ"
        else:
            verdict = "не рекомендуется без смены профиля"
        
        comment = (
            f"Кандидат «{resume.get('position', '—')}» ({resume.get('name', '—')}): "
            f"совпадение ключевых требований {len(matched)}/{len(keywords)}. "
            f"Совпали: {', '.join(matched[:6]) or 'почти ничего'}. "
            f"{'Пробелы: ' + ', '.join(gaps) + '. ' if gaps else ''}"
            f"Опыт {months} мес. Навыки: {skills}. "
            f"{verdict.capitalize()}."
        )
        return {"score": score, "comment": comment}

    def _heuristic_evaluate_batch(self, batch, context_text, job_description="", specialization=""):
        return [
            self._heuristic_score(r, context_text, job_description, specialization)
            for r in batch
        ]

    def _merge_llm_and_heuristic(self, llm_results, batch, context_text, job_description, specialization):
        merged = []
        for llm, resume in zip(llm_results, batch):
            heur = self._heuristic_score(resume, context_text, job_description, specialization)
            llm_score = llm.get("score", 0)
            heur_score = heur["score"]
            final = max(0, min(10, round(0.2 * llm_score + 0.8 * heur_score)))
            comment = (llm.get("comment") or "").strip() or heur["comment"]
            merged.append({
                "score": final,
                "comment": self._strip_score_from_comment(comment),
            })
        return merged
    
    def _ensure_score_spread(self, results, resumes, context_text, job_description, specialization):
        if len(results) < 3:
            return results
        scores = [r["score"] for r in results]
        if max(scores) - min(scores) >= 3:
            return results
        
        ranked_indices = sorted(
            range(len(resumes)),
            key=lambda i: self._heuristic_score(
                resumes[i], context_text, job_description, specialization
            )["score"],
            reverse=True,
        )
        n = len(ranked_indices)
        spread_targets = [max(2, min(10, round(9 - (i * 7 / max(n - 1, 1))))) for i in range(n)]

        for rank, idx in enumerate(ranked_indices):
            results[idx]["score"] = spread_targets[rank]
        return results


    def evaluate(
        self,
        resumes,
        prompt_builder,
        batch_size=2,
        delay_range=None,
        context_text="",
        job_description="",
        specialization="",
    ):
        results = []
        if not resumes:
            return results

        use_api = self._api_available()
        if use_api:
            batch_size = min(self.eval_batch_size, len(resumes))
            delay_range = delay_range or (self.request_delay_sec, self.request_delay_sec + 0.5)
        else:
            batch_size = min(batch_size, len(resumes))
            delay_range = delay_range or (0, 0)

        for i in range(0, len(resumes), batch_size):
            batch = resumes[i : i + batch_size]
            if use_api:
                batch_text = "\n---\n".join(self.format_resume_compact(r) for r in batch)
            else:
                batch_text = "\n\n---\n\n".join(self.format_resume(r) for r in batch)
            prompt = prompt_builder(batch_text, for_api=use_api)

            try:
                response_text = self.make_gemini_request(prompt) if use_api else None
                if response_text:
                    batch_results = self.safe_json_parse(response_text, len(batch))
                    batch_results = self._merge_llm_and_heuristic(
                        batch_results, batch, context_text, job_description, specialization
                    )
                else:
                    batch_results = self._heuristic_evaluate_batch(
                        batch, context_text, job_description, specialization
                    )
                results.extend(batch_results)
            except Exception as e:
                current_app.logger.error(f"Ошибка в evaluate: {e}")
                results.extend(
                    self._heuristic_evaluate_batch(
                        batch, context_text, job_description, specialization
                    )
                )

            if use_api and i + batch_size < len(resumes):
                time.sleep(random.uniform(*delay_range))

        return self._ensure_score_spread(
            results, resumes, context_text, job_description, specialization
        )

    _SCORING_RUBRIC = """
Строгая шкала (не завышай):
10 — идеальное попадание в стек, опыт и уровень;
8-9 — сильное совпадение, 1–2 незначительных пробела;
6-7 — частичное совпадение, есть переносимый опыт;
4-5 — слабое совпадение, смежная роль или нехватка ключевых навыков;
2-3 — почти не подходит;
0-1 — не подходит.
Запрещено ставить всем 7-8. Оценивай каждого независимо и строго по пробелам в стеке/опыте."""

    _COMMENT_INSTRUCTIONS_API = (
        'Поле "comment": 4–6 предложений (профиль, плюсы, минусы, вывод, рекомендация HR). '
        'Не указывай числовую оценку: не пиши «балл», «итог N/10», «оценка N» — только в поле score. '
        'Без markdown.'
    )

    def build_resume_prompt(self, batch_text, job_description, specialization, salary_to, for_api=False):
        _ = salary_to
        if for_api:
            job_description = self._truncate_text(job_description or "", 900)
        compare_hint = ""
        if batch_text.count("---") >= 1:
            compare_hint = " Сравни кандидатов между собой: лучшему — выше балл, слабому — ниже."
        return f"""Оцени кандидатов по вакансии. Специализация: {specialization or '—'}.
Требования: {job_description}
{self._SCORING_RUBRIC}{compare_hint}
Резюме:
{batch_text}
{self._COMMENT_INSTRUCTIONS_API}
JSON: {{"results": [{{"score": 0-10, "comment": "текст"}}, ...]}} — порядок как в резюме."""

    def build_response_prompt(
        self, batch_text, vacancy, job_description, vacancy_name, for_api=False
    ):
        if for_api:
            vacancy_text = self.format_vacancy_compact(vacancy, max_desc_chars=900)
            job_description = self._truncate_text(job_description or "", 400)
        else:
            vacancy_text = self.format_vacancy(vacancy)
        return f"""Оцени отклики на вакансию «{vacancy_name}».
Вакансия: {vacancy_text}
Уточнения HR: {job_description}
Резюме:
{batch_text}
{self._COMMENT_INSTRUCTIONS_API}
JSON: {{"results": [{{"score": 0-10, "comment": "текст"}}, ...]}} — порядок как в резюме."""

    def evaluate_resumes(self, resumes, job_description, specialization, salary_to, batch_size=2):
        context = f"{specialization}\n{job_description}"
        return self.evaluate(
            resumes,
            lambda bt, for_api=False: self.build_resume_prompt(
                bt, job_description, specialization, salary_to, for_api=for_api
            ),
            batch_size=batch_size,
            context_text=context,
            job_description=job_description or "",
            specialization=specialization or "",
        )

    def evaluate_responses(self, resumes, vacancy, job_description, vacancy_name, batch_size=2):
        vacancy_text = self.format_vacancy_compact(vacancy) if self._api_available() else self.format_vacancy(vacancy)
        context = f"{vacancy_name}\n{vacancy_text}\n{job_description}"
        return self.evaluate(
            resumes,
            lambda bt, for_api=False: self.build_response_prompt(
                bt, vacancy, job_description, vacancy_name, for_api=for_api
            ),
            batch_size=batch_size,
            context_text=context,
            job_description=job_description or "",
            specialization=vacancy_name or "",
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

        vacancy_short = self._truncate_text(job_description, 1200)
        roles_hint = (
            "1 разработчик, 10 frontend, 124 тестировщик, 156 аналитик, 73 дизайнер, "
            "3 product manager, 6 маркетолог, 7 бухгалтер, 8 юрист, 96 инженер, "
            "165 devops, 121 сисадмин, 150 HR"
        )
        prompt = f"""Составь параметры поиска по тестовой БД резюме (не HH).
role.id: {roles_hint}. area.id: 1 Москва, 2 СПб, 88 Казань, 3 Екатеринбург.

Вакансия: {vacancy_short}

JSON: {{"text_blocks": [{{"text": "...", "text.logic": "all", "text.field": "everywhere", "text.period": ""}}], "professional_role": ["1"], "per_page": 10}}"""

        try:
            response_text = self.make_gemini_request(prompt, max_output_tokens=400)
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
