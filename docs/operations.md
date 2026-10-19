# Запуск, конфигурация и эксплуатация

## Запуск

Нужны Docker Engine и Docker Compose с поддержкой `--wait`. Используется
корневой `docker-compose.yml`, без дополнительных файлов и явного имени проекта.
Образ приложения собирается из исходников; каталоги исходников в него не монтируются.

Перед запуском задайте в окружении Compose непустые `SECRET_KEY`,
`POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD`, `OPENROUTER_API_KEY`.
Их обязательность определяется выражениями `${...:?Set ...}` в Compose.
Шаблон публичных настроек — [`.env.example`](../.env.example); реальные значения
секретов в документацию не включаются.

```sh
docker compose up -d --build --wait
docker compose ps
docker compose stop
```

`--wait` ожидает доступных проверок здоровья и запуска остальных сервисов,
но не проверяет все пользовательские сценарии.

| Сервис | Реализация | Доступ с хоста |
| --- | --- | --- |
| nginx | nginx 1.28.0, TLS и reverse proxy | `https://localhost/home`, HTTP перенаправляется с кодом 308 |
| app | Python 3.12.15, один worker Gunicorn | Порт не опубликован; внутри сети `app:8000` |
| db | PostgreSQL 16.10 | Порт не опубликован |
| prometheus | Prometheus 3.5.0 | `http://localhost:9090` |
| grafana | Grafana 12.1.1 | `http://localhost:3000` |
| cadvisor | cAdvisor 0.55.1 | Внутри сети порт 8080 |
| postgres-exporter | postgres-exporter 0.17.1 | Внутри сети порт 9187 |

Опубликованные порты привязаны к `127.0.0.1`. Для всех сервисов задан
`restart: unless-stopped`. cAdvisor работает с `privileged: true`, PID namespace
хоста и системными монтированиями; скрипт `docker/cadvisor-entrypoint.sh`
учитывает Docker Desktop / WSL.

## Настройки приложения

Значения ниже взяты из `config.py`, а не из состояния окружения запущенного сервера.

| Переменная | Поведение по умолчанию |
| --- | --- |
| `SECRET_KEY` | `dev-key`; Compose требует явное непустое значение |
| `POSTGRES_USER`, `POSTGRES_DB` | `exactmatch` |
| `POSTGRES_PASSWORD` | Без значения по умолчанию; обязателен в Compose |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `db`, `5432` |
| `DATABASE_URL` | Переопределяет подключение; допускается только PostgreSQL |
| `GROQ_API_KEY` | Пустой ключ, используется эвристика |
| `GROQ_MODEL` | `llama-3.1-8b-instant` |
| `GROQ_REQUEST_TOKEN_BUDGET` | `3500` |
| `GROQ_MAX_OUTPUT_TOKENS` | `900` |
| `GROQ_EVAL_BATCH_SIZE` | `1` |
| `GROQ_REQUEST_DELAY_SEC` | `2.5` |
| `HH_CLIENT_ID`, `HH_CLIENT_SECRET`, `HH_REDIRECT_URI` | Пустые значения |
| `HH_EMPLOYER_ID` | Строка из одного пробела; локальные вакансии от неё не зависят |

Compose передаёт приложению только `SECRET_KEY`, параметры PostgreSQL и
`OPENROUTER_API_KEY`. Текущий код не читает `OPENROUTER_API_KEY`, а Compose
не передаёт `GROQ_*` и `HH_*`. Поэтому штатный запуск этого Compose использует
эвристическую оценку даже при заполненном `OPENROUTER_API_KEY`.
Само наличие переменной в окружении хоста не передаёт её автоматически контейнеру.
Это текущее расхождение конфигурации и кода, а не действующая интеграция OpenRouter.

## Данные и команды

Entrypoint запускает `init-db`, затем `seed-demo-if-empty`, затем Gunicorn.
Приложение ожидает здоровую БД, nginx — здоровое приложение.

```sh
docker compose exec app python -m flask --app app:create_app init-db
```

`init-db` создаёт отсутствующие таблицы и расширяет старый `users.password`
до 255 символов. Произвольные изменения существующей схемы не применяются.
Flask-Migrate подключён, но каталога миграций в репозитории нет.

`seed-demo-if-empty` запускает наполнение только при отсутствии вакансий.
Команда `seed-demo` выполняет синхронизацию: дополняет резюме и роли, обновляет
описания и профили, пересоздаёт часть связей откликов. Это не безусловно
безопасная операция для существующих данных; её запускают по отдельной задаче
с резервной копией.

| Именованный том | Содержимое |
| --- | --- |
| `pgdata` | PostgreSQL |
| `nginx-certs` | TLS-материал nginx |
| `prometheus-data` | Данные Prometheus |
| `grafana-data` | Данные Grafana |

Остановка через `docker compose stop` сохраняет тома. Не удаляйте тома ради
проверки запуска. TLS-сертификат для localhost создаётся скриптом nginx на 365 дней
при первом запуске; браузер предупреждает о недоверенном издателе.
Существующая полная пара повторно используется, автоматического продления нет.
При неполной паре скрипт завершает запуск с ошибкой.

## Диагностика и мониторинг

```sh
docker compose logs --tail=100 app nginx db
curl -k https://localhost/health
```

`-k` здесь нужен для локального самоподписанного сертификата.
`GET /health` выполняет `SELECT 1`: JSON `{"status":"ok"}` и 200 при успехе,
`{"status":"unavailable"}` и 503 при ошибке SQLAlchemy.
Проверки контейнеров: `pg_isready` у БД, HTTP `/health` у приложения и HTTPS
`/health` через nginx. Готовность внешних LLM / HH API этим не проверяется.

`GET /metrics` публикует `http_requests_total` и гистограмму
`http_request_duration_seconds` с метками `method`, `route`, `status`.
Маршрут — шаблон Flask либо `unmatched`; `/metrics` исключён из учёта.
Реестр живёт в процессе, поэтому после перезапуска счётчики обнуляются.
HTTP-логи приложения содержат метод, шаблон маршрута, статус и длительность;
access log nginx отключён. `/health` и `/metrics` не требуют сессии и доступны
через общий прокси nginx.

Prometheus опрашивает `app`, `cadvisor`, `postgres-exporter` каждые 15 секунд.
Grafana получает источник Prometheus и дашборд ExactMatch из provisioning:
частота запросов, доля 5xx, p95 задержки, CPU и память контейнеров, подключения БД.
В этих HTTP-панелях исключён `/health`.
Правило `ExactMatch unavailable` проверяется каждые 30 секунд и использует
`up{job="app"}` с выдержкой 30 секунд; отсутствие данных и ошибки также вызывают
Alerting. Это проверка сбора метрик, а не SQL-доступности через `/health`.
Настройки получателей уведомлений в provisioning не заданы.
