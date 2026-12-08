
import json
import sqlite3
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

BASE_DIR = Path(__file__).parent
DATABASE = BASE_DIR / "tasks.db"
JSON_FILE = BASE_DIR / "tasks.json"


def init_db(db_path=None):
    if db_path is None:
        db_path = DATABASE

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL
            )
        """)


def get_tasks(db_path=None):
    if db_path is None:
        db_path = DATABASE

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, title FROM tasks ORDER BY id"
        ).fetchall()

        return [dict(row) for row in rows]


def export_tasks(json_path=None, db_path=None):
    if json_path is None:
        json_path = JSON_FILE

    if db_path is None:
        db_path = DATABASE

    tasks = get_tasks(db_path)

    Path(json_path).write_text(
        json.dumps(tasks, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def read_tasks(json_path=None):
    if json_path is None:
        json_path = JSON_FILE

    try:
        return json.loads(
            Path(json_path).read_text(encoding="utf-8")
        )
    except (FileNotFoundError, json.JSONDecodeError):
        return []


@app.route("/tasks", methods=["GET"])
def list_tasks():
    return jsonify(get_tasks())


@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True)

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("title"), str)
        or not data["title"].strip()
    ):
        return jsonify({"error": "Поле title є обов'язковим"}), 400

    title = data["title"].strip()

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title) VALUES (?)",
            (title,)
        )
        task_id = cursor.lastrowid

    export_tasks()

    return jsonify({"id": task_id, "title": title}), 201


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

    if cursor.rowcount == 0:
        return jsonify({"error": "Завдання не знайдено"}), 404

    export_tasks()

    return jsonify({"message": "Завдання видалено"}), 200


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
