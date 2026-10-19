# ExactMatch

Настройки находятся в корневом `.env` (шаблон — `.env.example`). Запуск:

```sh
docker compose up -d --build --wait
```

Приложение: https://localhost/home. HTTP автоматически перенаправляется на HTTPS.
Самоподписанный сертификат создаётся при первом запуске nginx и хранится вместе
с приватным ключом в Docker-томе `nginx-certs`, вне Git. Браузер покажет
предупреждение о недоверенном сертификате.

```sh
docker compose stop
```

[Конфигурация и проверки лабораторной](docs/lr1-report.md).
