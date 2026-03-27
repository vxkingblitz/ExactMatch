import requests
import time
import random
import json
import re
import os   
from flask import current_app

class GeminiService:
    def __init__(self):
        self.configure_gemini()

    def configure_gemini(self, api_key=None):
        if api_key is None:
            api_key = current_app.config.get("GEMINI_API_KEY")
        self.api_key = api_key
        self.proxies = None
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def make_gemini_request(self, prompt, model_name="gemini-2.5-flash"):

        url = f"{self.base_url}/{model_name}:generateContent?key={self.api_key}"
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 2000,
                "responseMimeType": "application/json"
            }
        }

        try:            
            response = requests.post(
                url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                proxies=self.proxies,
                timeout=120
            )

            if response.status_code == 200:
                data = response.json()

                if 'candidates' in data and data['candidates']:
                    text = data['candidates'][0]['content']['parts'][0]['text']
                    return text.strip()
                else:
                    current_app.logger.error(f"Unexpected response format: {data}")
                    return None
            else:
                current_app.logger.error(f"Gemini API error {response.status_code}: {response.text}")
                return None
        except requests.exceptions.ProxyError as e:
            current_app.logger.error(f"Proxy connection error: {e}")
            return None
        except requests.exceptions.ConnectTimeout as e:
            current_app.logger.error(f"Connection timeout: {e}")
            return None
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"Request failed: {e}")
            return None
        except Exception as e:
            current_app.logger.error(f"Unexpected error: {e}")
            return None
    
    def format_resume(self, resume):
        exp_text = []
        for exp in (resume.get("experience") or []):
            if isinstance(exp, dict):
                company = exp.get("company") or "—"
                position = exp.get("position") or "—"
                start = exp.get("start") or ""
                end = exp.get("end") or "по настоящее время"
                description = (exp.get("description") or "").strip()
                exp_text.append(
                    f"Компания: {company}\n"
                    f"Должность: {position}\n"
                    f"Период: {start} — {end}\n"
                    f"Описание: {description}\n"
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
        if not skills:
            skills = "Навыки не указаны"
        total_months = (resume.get("total_experience") or {}).get("months", "—")
        employment_form = ", ".join(resume.get("employment_form") or [])
        work_format = ", ".join(resume.get("work_format") or [])
        return f"""
Имя: {resume.get('name','скрыто')}
Возраст: {resume.get('age','не указан')}
Пол: {resume.get('gender','не указан')}
Позиция: {resume.get('position','—')}
Местоположение: {resume.get('area','—')}
Общий опыт работы (мес.): {total_months}
Опыт работы:
{exp_jobs_str}
Образование:
{edu_list_str}
Навыки:
{skills}
Желаемая зарплата: {salary_amount} {salary_currency}
Формат занятости: {employment_form}
Формат работы: {work_format}
"""
    def format_vacancy(self, vacancy: dict) -> str:
        return f"""
Название: {vacancy.get('name','—')}
Описание: {vacancy.get('description','—')}
Опыт: {vacancy.get('experience', {}).get('name',"-")}
Занятость: {vacancy.get('employment',{}).get('name','—')}
График: {vacancy.get('schedule',{}).get('name','—')}
Формат: {', '.join([wf.get('name','') for wf in vacancy.get('work_format',[])])}
Специализация: {', '.join([pr.get('name','') for pr in vacancy.get('professional_roles',[])])}
Ключевые навыки: {', '.join([ks.get('name','') for ks in vacancy.get('key_skills',[])])}
"""
    def _clean_json_text(self, text: str) -> str:
        if not text:
            return ""
        cleaned = text.strip()
        cleaned = re.sub(r"```\s*json\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("```", "")
        cleaned = re.sub(r"^\s*(json\s*:|ответ\s*:|response\s*:)", "", cleaned, flags=re.IGNORECASE)
        return cleaned.strip()

    def safe_json_parse(self, text, batch_size):
        if not text:
            return [{"score": 0, "comment": "Пустой ответ от API"} for _ in range(batch_size)]

        cleaned = (text or "").strip()


        cleaned = re.sub(r"```[\s]*json[\s]*", "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("```", "").strip()

        parsed = None

        try:
            parsed = json.loads(cleaned)
        except Exception:
            parsed = None

        if parsed is None:
            m = re.search(r"\[[\s\S]*\]", cleaned)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                except Exception:
                    parsed = None

        if parsed is None:
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                except Exception:
                    parsed = None

        if isinstance(parsed, dict):
            parsed = [parsed]

        if not isinstance(parsed, list):
            return [{"score": 0, "comment": "Ошибка анализа: невалидный JSON"} for _ in range(batch_size)]

        if len(parsed) < batch_size:
            parsed.extend(
                [{"score": 0, "comment": "Ошибка анализа: неполный ответ"} for _ in range(batch_size - len(parsed))]
            )
        if len(parsed) > batch_size:
            parsed = parsed[:batch_size]

        out = []
        for item in parsed:
            if isinstance(item, dict):
                out.append({
                    "score": item.get("score", 0),
                    "comment": item.get("comment", "")
                })
            else:
                out.append({"score": 0, "comment": "Ошибка анализа: неверный формат элемента"})
        return out


    def evaluate(self, resumes, prompt_builder, batch_size=5, delay_range=(2, 4)):
        results = []
        if not resumes:
            return results
        batch_size = min(batch_size, len(resumes))
        for i in range(0, len(resumes), batch_size):
            batch = resumes[i:i+batch_size]
            batch_text = "\n\n---\n\n".join([self.format_resume(r) for r in batch])
            prompt = prompt_builder(batch_text)
            try:
                response_text = self.make_gemini_request(prompt)
                if response_text:
                    batch_results = self.safe_json_parse(response_text, len(batch))
                    results.extend(batch_results)
                else:
                    current_app.logger.error("Пустой ответ от Gemini API")
                    results.extend([{"score": 0, "comment": "Ошибка соединения с API"} for _ in batch])
            except Exception as e:
                current_app.logger.error(f"Ошибка в evaluate: {e}")
                results.extend([{"score": 0, "comment": f"Ошибка анализа: {e}"} for _ in batch])
            time.sleep(random.randint(*delay_range))
        return results
    
    def build_resume_prompt(self, batch_text, job_description, specialization, salary_to):
        return f"""Ты профи HR-аналитик, глубоко разбирающийся в подборе кандидатов. 
Твоя задача – сравнить резюме кандидата и текст вакансии на специальность {specialization}.
Оцени соответствие по 10-балльной шкале и объясни, почему кандидат подходит или не подходит. 
Просмотри его предыдущие места работы, их смежность с {specialization}, то сколько у него опыта.
Его образование не должно играть большой роли при оценке, но если есть профильное высшее образование, то это будет плюсом 

Вакансия:
{job_description}

Резюме:
{batch_text}

Верни строго JSON-массив, где для каждого кандидата из батча один объект:
[
{{"score": 0-10, "comment": "строка"}},
{{"score": 0-10, "comment": "строка"}},
...
]
Ничего кроме JSON не возвращай.
"""
    
    def build_response_prompt(self, batch_text, vacancy, job_description, vacancy_name):
        vacancy_text = self.format_vacancy(vacancy)

        return f"""Ты профи HR-аналитик, глубоко разбирающийся в подборе кандидатов. 
Твоя задача – сравнить резюме кандидата и текст вакансии на специальность {vacancy_name}.
Оцени соответствие по 10-балльной шкале и объясни, почему кандидат подходит или не подходит. 
Просмотри его предыдущие места работы, их смежность со специализацией вакансии.Обрати внимание на его опыт(чем больше в данной сфере, тем лучше).
Его образование не имеет должно играть большой роли при оценке, но если есть профильное высшее образование, то это будет небольшим плюсом

Вакансия:
{vacancy_text}

Уточнения:
{job_description}

Резюме:
{batch_text}

Верни строго JSON-массив, где для каждого кандидата из батча один объект:
[
{{"score": 0-10, "comment": "строка"}},
{{"score": 0-10, "comment": "строка"}},
...
]
Ничего кроме JSON не возвращай.
"""
    
    def evaluate_resumes(self, resumes, job_description, specialization, salary_to, batch_size=5):
        return self.evaluate(
            resumes,
            lambda bt: self.build_resume_prompt(bt, job_description, specialization, salary_to),
            batch_size=batch_size
        )
    
    def evaluate_responses(self, resumes, vacancy, job_description, specialization, batch_size=5):
        return self.evaluate(
            resumes,
            lambda bt: self.build_response_prompt(bt, vacancy, job_description, specialization),
            batch_size=batch_size
        )
    
    def parse_json_object(self, text: str) -> dict:
        if not text:
            return {}
        
        try:
            data = json.loads(text)
            if isinstance(data, list) and data:
                return data[0]
            if isinstance(data, dict):
                return data
        except Exception:
            cleaned = re.sub(r"(?:json)?|", "", text).strip()
            match = re.search(r"\{.*\}", cleaned, re.S)
            if match:
                try:
                    data = json.loads(match.group(0))
                    if isinstance(data, dict):
                        return data
                except Exception as e:
                    current_app.logger.error(f"Ошибка парсинга JSON smart_search: {e}, текст: {cleaned[:300]}")
        return {}
    
    def build_smart_search(self, vacancy):
        results = []

        if not vacancy:
            return results
        
        prompt = f"""Ты профи HR-аналитик, тебе нужно будет считать данные из текста вакансии. На основе этого текста, тебе нужно будет создать query-параметры. Для отпарвки их в API HH.
        Важно чтобы параметры полностью отражали ВСЕ требования вакансии. Если нужно, создавай несколько параметров text с разными значениями text.logic, text.field, text.period, для более точного поиска.
        К примеру если указана должность, то для нее text.field=title, если какой-то навык, то для него text.field=skills и так далее. 
        После составления параметров, верни только их, строго в формате JSON.

        Вакансия на которую нужно создать параметры:
        {vacancy}

        Перечисленны Query-parameter'ы, из которых ты должен сосотавить поисковой запрос.Выбери наиболее подходящии для вакансии, которая была описанна:
        text - (string) Поисковая фраза. Метод найдет резюме, в которых встречаются все слова заданной фразы. Особенности: 1.Можно указать несколько значений. Каждое дополнительное значение уточняет поиск. 2. В качестве поисковой фразы можно использовать язык поисковых запросов. 3. Для тонкой настройки по фразе можно использовать параметры text.logic, text.field, text.period. При использовании дополнительных text.* полей, необходимо указывать весь набор (триаду) параметров (пример использования)
        text.logic - (string) Описывает, как производится поиск. Возможные значения: 1. all 2. any 3. phrase 4.
        text.field - (string) Описывает, где должны встречаться слова из поисковой фразы text. Можно указать несколько значений через запятую, например ?text.field=education,keywords. Возможные значения: 1.everywhere 2.tittle 3.education 4.skills 5.experience 6.experience_company 7.experience_position 8.experience_description 
        text.period - (string) Период опыта работы. Параметр имеет смысл только при text.field равным одному из значений: experience, experience_company, experience_position, experience_description, но указывать его необходимо всегда при указании других text.*. Если параметр не имеет смысла, то его значение можно оставить пустым
        text.company_size - (string) Размер компании, в которой у соискателя имеется опыт работы. Параметр применяется только в случае, если text.field имеет одно из следующих значений: workplaces, workplace_organization, workplace_position, workplace_description. Возможные значения: 1. any - любой размер компании 2. small - компании численностью до 100 человек 3. medium - компании численностью 100-1000 человек 4. large - компании численностью более 1000 человек. Количество значений этого параметра должно соответствовать количеству значений в text, text.field и text.logic
        age_from - (string) Нижняя граница возраста соискателя в годах. По умолчанию в выдачу добавляются также резюме с неуказанным возрастом. Для выдачи резюме только с указанным возрастом передайте значение only_with_age в параметре label
        age_to - (string) Верхняя граница возраста соискателя в годах. По умолчанию в выдачу добавляются также резюме с неуказанным возрастом. Для выдачи резюме только с указанным возрастом передайте значение only_with_age в параметре label
        area - (string) Регион. Требуется указать значение id. Можно указать несколько значений. По умолчанию выбираются резюме, в которых соискатели живут в указанных регионах или готовы в них переехать. Поменять это поведение поиска можно, указав параметр relocation
        relocation - (string) Готовность к переезду. Возможные значения: 1.living_or_relocation 2.living 3.living_but_relocation 4.relocation
        period - (number) Поиск ведется по резюме, опубликованным за указанный период в днях. Если период не указан, поиск ведется без ограничений по дате публикации
        date_from - (string) Дата, от которой нужно начать поиск. Значение указывается в формате ISO 8601 — YYYY-MM-DD или с точностью до секунды YYYY-MM-DDThh:mm:ss±hhmm. Нельзя передавать вместе с параметром period
        date_to - (string) Дата, до которой нужно искать. Значение указывается в формате ISO 8601 — YYYY-MM-DD или с точность до секунды YYYY-MM-DDThh:mm:ss±hhmm. Можно передавать только в паре с параметром date_from. Нельзя передавать вместе с параметром period
        employment - (string) Тип занятости. Возможные значения: 1.full 2.part 3.project 4.volunteer 5.probation (Стажировка). Можно указать несколько значений
        gender - (string) Пол соискателя. Возможные значения: 1. male 2. female. По умолчанию вне зависимости от значение параметра будут найдены резюме, в которых пол не указан, исключить из поисковой выдачи такие резюме можно с помощью параметра label=only_with_gender
        currency - (string) Код валюты. Возможные значения: 1. RUR (Рубли) 2. USD (Доллары) 3. EUR (Евро).
        salary_from - (number) Нижняя граница желаемой заработной платы (ЗП). По умолчанию в выдачу добавляются также резюме с неуказанной ЗП. Для выдачи резюме только с указанной ЗП передайте параметр label=only_with_salary
        salary_to - (number) Верхняя граница желаемой заработной платы (ЗП). По умолчанию в выдачу добавляются также резюме с неуказанной ЗП. Для выдачи резюме только с указанной ЗП передайте параметр label=only_with_salary
        schedule - (string) График работы. Возможные значения: 1.fullDay 2.shift 3.flexible 4.remote 5.flyInFlyOut. Можно указать несколько значений
        order_by - (string) Сортировка списка резюме. Возможные значения: relevance. Обязательно к использования для каждого поиска!
        by_text_prefix - (boolean) Если true, включается поиск по префиксу. Для каждого параметра text будут находиться не только полные совпадения слов, но еще и слова, начинающиеся с text. По умолчанию — false
        job_search_status - (string) Статус поиска работы. Возможные значения: 1.active_search 2.looking_for_offers 3.not_looking_for_job 4.has_job_offer 5.accepted_job_offer
        filter_exp_period - (string) Период, за который у соискателя должен присутствовать опыт работы в отрасли, указанной в параметре filter_exp_industry. Возможные значения: 1.all_time - за все время 2.last_year - за последний год 3.last_three_years - за последние 3 года 4.last_six_years - за последние 6 лет. По умолчанию равен all_time
        with_job_search_status - (boolean) Параметр для просмотра в резюме статуса поиска кандидата
        education_levels - (string) Требуемый уровень образования соискателя. Возможные значения: 1.secondary 2.special_secondary 3.unfinished_higher 4.higher 5.bachelor 6.master 7.candidate 8.doctor. Если параметр не указан, поиск ведется без ограничений на уровень образования
        Примеры поисковых запросов:
        1. GET /resumes?text=программист – найдет все резюме, в любом месте которого встречается заданное слово 'программист'.
        2. GET /resumes?text=программист&text=java – найдет резюме, в любом месте которого встречаются слова 'программист' и 'java'.
        3. GET /resumes?text=программист%20java&text.logic=any&text.field=everywhere&text.period=all_time – найдет резюме, в любом месте которого встречается любое из слов заданной фразы в параметре text ('программист' или 'java'). При использовании дополнительных полей, они должны быть указаны все.
        4. GET /resumes?text=Headhunter&text.logic=all&text.field=experience&text.period=last_three_years – найдет все резюме, в опыте работы которых за последние 3 года встречается 'Headhunter'.
        5. GET /resumes?text=менеджер%20проекта&text.logic=all&text.field=experience%2Cskills&text.period=last_year&text=ответственный&text.logic=all&text.field=everywhere&text.period=all_time – найдет все резюме, в опыте работы за последний год и ключевых навыках которых встречаются слова 'менеджер' и 'проекта', а также слово 'ответственный' в любом месте резюме. Отметим, что дополнительные параметры text.logic=all&text.field=experience%2Cskills&text.period=last_year указаны для text=менеджер%20проекта, а text.logic=all&text.field=everywhere&text.period=all_time для параметра text=ответственный
        """

        try:
            response_text = self.make_gemini_request(prompt)
            if response_text:
                return self.parse_json_object(response_text)
            else:
                current_app.logger.error("Пустой ответ от Gemini API в smart_search")
                return {}
        except Exception as e:
            current_app.logger.error(f"Ошибка в smart_search: {e}")
            return {}
        

gemini_service = GeminiService()