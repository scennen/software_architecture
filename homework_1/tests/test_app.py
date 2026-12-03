import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


class FakeRedis:
    def __init__(self):
        self.data = {}
        self.hashes = {}

    def ping(self):
        return True

    def get(self, key):
        return self.data.get(key)

    def setex(self, key, _ttl, value):
        self.data[key] = value

    def delete(self, key):
        self.data.pop(key, None)
        self.hashes.pop(key, None)

    def hincrby(self, key, field, amount):
        cart = self.hashes.setdefault(key, {})
        cart[field] = str(int(cart.get(field, "0")) + amount)
        return int(cart[field])

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    fake_redis = FakeRedis()

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    monkeypatch.setattr("app.main.engine", engine)
    monkeypatch.setattr("app.main.get_redis", lambda: fake_redis)
    monkeypatch.setattr("app.modules.catalog.get_redis", lambda: fake_redis)
    monkeypatch.setattr("app.modules.orders.get_redis", lambda: fake_redis)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_shop_flow(client):
    r = client.post("/users/register", json={"email": "ivan@mail.ru", "name": "Ivan", "password": "secret"})
    assert r.status_code == 201

    r = client.post("/users/login", json={"email": "ivan@mail.ru", "password": "secret"})
    assert r.status_code == 200
    auth = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.post("/catalog/products", json={"title": "Клавиатура", "price": 5000, "stock": 5})
    assert r.status_code == 201
    product_id = r.json()["id"]

    r = client.get("/catalog/products")
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.post("/orders/cart", json={"product_id": product_id, "qty": 2}, headers=auth)
    assert r.status_code == 201
    assert r.json()["cart"] == {str(product_id): "2"}

    r = client.post("/orders", headers=auth)
    assert r.status_code == 201
    assert r.json()["total_amount"] == 10000.0
    order_id = r.json()["id"]

    r = client.post("/payments", json={"order_id": order_id}, headers=auth)
    assert r.status_code == 201
    assert r.json()["status"] == "succeeded"

    r = client.get(f"/orders/{order_id}", headers=auth)
    assert r.json()["status"] == "paid"
