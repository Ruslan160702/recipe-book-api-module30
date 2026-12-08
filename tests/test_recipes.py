import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(TEST_DATABASE_URL)

TestingSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture
async def client():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_create_recipe(client):
    response = await client.post(
        "/recipes/",
        json={
            "title": "Паста Карбонара",
            "cooking_time": 25,
            "ingredients": [
                "Спагетти",
                "Бекон",
                "Яйца",
            ],
            "description": "Классическая итальянская паста.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Паста Карбонара"
    assert data["cooking_time"] == 25
    assert data["views"] == 0


@pytest.mark.asyncio
async def test_recipe_views_increment(client):
    create_response = await client.post(
        "/recipes/",
        json={
            "title": "Борщ",
            "cooking_time": 90,
            "ingredients": ["Свёкла", "Картофель", "Мясо"],
            "description": "Традиционный домашний борщ.",
        },
    )

    recipe_id = create_response.json()["id"]

    first_view = await client.get(f"/recipes/{recipe_id}")
    assert first_view.status_code == 200
    assert first_view.json()["views"] == 1

    second_view = await client.get(f"/recipes/{recipe_id}")
    assert second_view.json()["views"] == 2


@pytest.mark.asyncio
async def test_recipes_sorting(client):
    recipes = [
        {
            "title": "Борщ",
            "cooking_time": 90,
            "ingredients": ["Свёкла", "Мясо"],
            "description": "Вкусный домашний борщ.",
        },
        {
            "title": "Паста",
            "cooking_time": 25,
            "ingredients": ["Макароны", "Сыр"],
            "description": "Итальянская паста.",
        },
        {
            "title": "Омлет",
            "cooking_time": 10,
            "ingredients": ["Яйца", "Молоко"],
            "description": "Простой омлет на завтрак.",
        },
    ]

    recipe_ids = []

    for recipe in recipes:
        response = await client.post("/recipes/", json=recipe)
        assert response.status_code == 201
        recipe_ids.append(response.json()["id"])

    # Увеличиваем просмотры борща два раза.
    await client.get(f"/recipes/{recipe_ids[0]}")
    await client.get(f"/recipes/{recipe_ids[0]}")

    # Увеличиваем просмотры пасты один раз.
    await client.get(f"/recipes/{recipe_ids[1]}")

    response = await client.get("/recipes/")

    assert response.status_code == 200

    data = response.json()

    assert [recipe["title"] for recipe in data] == [
        "Борщ",
        "Паста",
        "Омлет",
    ]


@pytest.mark.asyncio
async def test_sorting_by_cooking_time(client):
    recipes = [
        {
            "title": "Борщ",
            "cooking_time": 90,
            "ingredients": ["Свёкла"],
            "description": "Домашний борщ.",
        },
        {
            "title": "Омлет",
            "cooking_time": 10,
            "ingredients": ["Яйца"],
            "description": "Простой омлет.",
        },
    ]

    for recipe in recipes:
        response = await client.post("/recipes/", json=recipe)
        assert response.status_code == 201

    response = await client.get("/recipes/")

    data = response.json()

    assert data[0]["title"] == "Омлет"
    assert data[1]["title"] == "Борщ"


@pytest.mark.asyncio
async def test_recipe_not_found(client):
    response = await client.get("/recipes/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Рецепт не найден"


@pytest.mark.asyncio
async def test_create_recipe_invalid_data(client):
    response = await client.post(
        "/recipes/",
        json={
            "title": "A",
            "cooking_time": -10,
            "ingredients": [],
            "description": "Bad",
        },
    )

    assert response.status_code == 422
