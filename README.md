# Архитектура ПО

Учебный проект (простой интернет-магазин на FastAPI, PostgreSQL и Redis) и домашние задания по курсу.

- `homework_1/` — модульный монолит (4 домена: `users`, `catalog`, `orders`, `payments`) и разбор архитектуры (`homework_1/report.md`)
- `homework_2/` — план выделения модуля `payments` в отдельный сервис (`homework_2/report.md`)
- `homework_3/` — базовый `Dockerfile` (меньше 300 МБ, `/health`, запуск не от root, логи в `stdout`)
- `homework_4/` — многоэтапный `Dockerfile` (295 МБ -> 184 МБ) и `compose.yaml` (`app` + `postgres` + `redis`)
