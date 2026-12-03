# Задание 3 — Контейнеризация в Docker

Веб-приложение интернет-магазина с эндпоинтом `/health` (в `app/main.py`) и одноэтапным `Dockerfile` на базе `python:3.12-slim` (запуск от `appuser`, логи пишутся в `stdout`, слушает `0.0.0.0:8000`).

Сборка и проверка:
```powershell
docker build -t simple-shop:v1 .
docker images simple-shop
docker run -d --name shop-v1 -p 8000:8000 simple-shop:v1
curl http://localhost:8000/health
docker logs shop-v1
docker exec -it shop-v1 sh
docker stop shop-v1 && docker rm shop-v1
```

Вывод `docker images simple-shop`:
```text
IMAGE            ID             DISK USAGE   CONTENT SIZE   EXTRA
simple-shop:v1   ed7cb04b0308        295MB         69.9MB
```
Размер образа — 295 МБ (меньше 300 МБ).
