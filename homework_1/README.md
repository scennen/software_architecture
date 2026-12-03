# Задание 1 — Архитектура проекта

Небольшой интернет-магазин на FastAPI: пользователи, каталог, корзина, заказы и оплата.

Что внутри:
- `app/` — код приложения, разбитый на 4 модуля (`users`, `catalog`, `orders`, `payments`)
- `tests/` — тесты на основной сценарий покупки и `/health`
- `report.md` — разбор архитектуры для первого домашнего задания (стиль, домены и почему пока остаётся монолит)

Как запустить локально:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

Тесты:
```powershell
pytest -v
```
