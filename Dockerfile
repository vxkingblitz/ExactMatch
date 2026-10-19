FROM python:3.12.15-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /srv/exactmatch

RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./

RUN python -c "from pathlib import Path; Path('/tmp/requirements.txt').write_text(Path('requirements.txt').read_text(encoding='utf-16'), encoding='utf-8')" && pip install --no-cache-dir -r /tmp/requirements.txt
RUN useradd --create-home --uid 10001 exactmatch

COPY --chown=exactmatch:exactmatch app ./app
COPY --chown=exactmatch:exactmatch config.py run.py ./
COPY --chown=exactmatch:exactmatch docker/entrypoint.sh ./entrypoint.sh

USER exactmatch

EXPOSE 8000

ENTRYPOINT ["sh", "./entrypoint.sh"]

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--error-logfile", "-", "run:app"]
