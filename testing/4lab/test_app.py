
import json
import sqlite3

import pytest

from app import app, init_db, export_tasks, read_tasks


@pytest.fixture
def setup_app(tmp_path):
    db_path = tmp_path / "test.db"
    json_path = tmp_path / "tasks.json"

    init_db(db_path)

    app.config["TESTING"] = True
    app.config["DATABASE"] = str(db_path)
    app.config["JSON_FILE"] = str(json_path)

    # Тимчасово підмінюємо шляхи для тестування
    import app as app_module
    app_module.DATABASE = db_path
    app_module.JSON_FILE = json_path

    with app.test_client() as client:
        yield client, db_path, json_path


def test_init_db(setup_app):
    client, db_path, json_path = setup_app

    with sqlite3.connect(db_path) as conn:
        result = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'"
        ).fetchone()

    assert result is not None


def test_export_tasks(setup_app):
    client, db_path, json_path = setup_app

    with sqlite3.connect(db_path) as conn:
        conn.execute("INSERT INTO tasks (title) VALUES (?)", ("Вивчити Flask",))

    export_tasks(json_path, db_path)

    data = read_tasks(json_path)

    assert len(data) == 1
    assert data[0]["title"] == "Вивчити Flask"


def test_export_empty_list(setup_app):
    client, db_path, json_path = setup_app

    export_tasks(json_path, db_path)

    assert read_tasks(json_path) == []


def test_read_corrupted_json(setup_app):
    client, db_path, json_path = setup_app

    json_path.write_text("{invalid json", encoding="utf-8")

    assert read_tasks(json_path) == []


def test_create_task(setup_app):
    client, db_path, json_path = setup_app

    response = client.post(
        "/tasks",
        json={"title": "Вивчити pytest"}
    )

    assert response.status_code == 201
    assert response.json["title"] == "Вивчити pytest"

    with sqlite3.connect(db_path) as conn:
        task = conn.execute(
            "SELECT title FROM tasks"
        ).fetchone()

    assert task[0] == "Вивчити pytest"

    assert read_tasks(json_path)[0]["title"] == "Вивчити pytest"


def test_get_tasks(setup_app):
    client, db_path, json_path = setup_app

    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json == []


def test_create_task_without_title(setup_app):
    client, db_path, json_path = setup_app

    response = client.post("/tasks", json={})

    assert response.status_code == 400
    assert "error" in response.json


def test_create_two_tasks_order(setup_app):
    client, db_path, json_path = setup_app

    client.post("/tasks", json={"title": "Перше завдання"})
    client.post("/tasks", json={"title": "Друге завдання"})

    with sqlite3.connect(db_path) as conn:
        tasks = conn.execute(
            "SELECT title FROM tasks ORDER BY id"
        ).fetchall()

    assert tasks == [
        ("Перше завдання",),
        ("Друге завдання",)
    ]


def test_delete_task(setup_app):
    client, db_path, json_path = setup_app

    response = client.post(
        "/tasks",
        json={"title": "Видалити це завдання"}
    )

    task_id = response.json["id"]

    delete_response = client.delete(f"/tasks/{task_id}")

    assert delete_response.status_code == 200

    with sqlite3.connect(db_path) as conn:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()

    assert task is None
    assert read_tasks(json_path) == []


def test_delete_nonexistent_task(setup_app):
    client, db_path, json_path = setup_app

    response = client.delete("/tasks/999")

    assert response.status_code == 404
