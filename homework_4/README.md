# Задание 4 — Многоэтапная сборка и Docker Compose

Здесь `Dockerfile` переписан на две стадии на базе `python:3.12-alpine`: в `builder` ставятся сборочные инструменты и зависимости в `/opt/venv` (после чего удаляется `pip`), а в финальный образ копируется только готовый `/opt/venv` и папка `app/`. Рядом лежит `compose.yaml` для запуска всего стека одной командой.

Что внутри:
- `Dockerfile` — многоэтапный образ приложения
- `Dockerfile.v1` — вариант из третьего задания (`python:3.12-slim`) для сравнения размера до и после
- `compose.yaml` — приложение + `postgres` (`volume pgdata`, `pg_isready` healthcheck) + `redis` (`redis-cli ping` healthcheck), запуск `app` только после `service_healthy`
- `.env.example` / `.env` — переменные окружения и пароли

Сравнение размера до / после (`docker images simple-shop`):
```text
IMAGE            ID             DISK USAGE   CONTENT SIZE   EXTRA
simple-shop:v1   ed7cb04b0308        295MB         69.9MB
simple-shop:v2   73e7a170a31d        184MB         44.7MB
```
- до (`Dockerfile.v1`, `python:3.12-slim`): **295 МБ** (контент 69.9 МБ)
- после (`Dockerfile`, многоэтапный `python:3.12-alpine`): **184 МБ** (контент 44.7 МБ)

Проверка запуска с нуля:
```powershell
copy .env.example .env   # если файла .env ещё нет
docker compose up -d --build
docker compose ps
curl http://localhost:8000/health
docker compose logs -f app
docker compose down
```
При проверке все 3 сервиса перешли в статус `healthy`, `/health` вернул `{"status":"ok","db":"ok","redis":"ok"}`, а весь сценарий (регистрация, логин, каталог, корзина, заказ, оплата) прошёл без ошибок.
