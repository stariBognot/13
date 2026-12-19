import os
import sqlite3
from contextlib import contextmanager
from kivy.app import App

DEFAULT_MATERIALS = ["Розетка", "Лічильник", "LED", "Трансформатор", "Витяжка"]


class DatabaseManager:
    def __init__(self, db_name="projects_calc.db"):
        app = App.get_running_app()
        self.db_path = os.path.join(app.user_data_dir, db_name) if app else db_name
        self.init_db()

    @contextmanager
    def connect(self):
        # звичайний "with sqlite3.connect()" не закриває з'єднання, тому закриваємо самі
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:  # commit або rollback
                yield conn
        finally:
            conn.close()

    def init_db(self):
        with self.connect() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, total_sum REAL NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS project_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER,
                material_name TEXT NOT NULL, quantity REAL NOT NULL,
                price REAL NOT NULL, item_sum REAL NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE)""")
            c.execute("""CREATE TABLE IF NOT EXISTS materials (
                name TEXT PRIMARY KEY, price REAL NOT NULL DEFAULT 0)""")
            c.executemany("INSERT OR IGNORE INTO materials (name) VALUES (?)",
                          [(m,) for m in DEFAULT_MATERIALS])

    def get_materials(self):
        """Словник {назва: остання ціна}."""
        with self.connect() as c:
            return dict(c.execute("SELECT name, price FROM materials ORDER BY rowid"))

    def get_all_projects(self):
        with self.connect() as c:
            rows = c.execute("SELECT id, name, total_sum FROM projects ORDER BY id DESC")
            return [{"id": i, "name": n, "total_sum": t} for i, n, t in rows]

    def get_project_details(self, project_id):
        with self.connect() as c:
            row = c.execute("SELECT name FROM projects WHERE id = ?", (project_id,)).fetchone()
            if not row:
                return None
            rows = c.execute("""SELECT material_name, quantity, price FROM project_items
                                WHERE project_id = ? ORDER BY id""", (project_id,))
            return {"name": row[0],
                    "items": [{"name": n, "quantity": q, "price": p} for n, q, p in rows]}

    def save_project(self, name, items, project_id=None):
        total = sum(i["item_sum"] for i in items)
        with self.connect() as c:
            if project_id:
                c.execute("UPDATE projects SET name = ?, total_sum = ? WHERE id = ?",
                          (name, total, project_id))
                c.execute("DELETE FROM project_items WHERE project_id = ?", (project_id,))
            else:
                project_id = c.execute("INSERT INTO projects (name, total_sum) VALUES (?, ?)",
                                       (name, total)).lastrowid
            for i in items:
                c.execute("""INSERT INTO project_items
                    (project_id, material_name, quantity, price, item_sum) VALUES (?,?,?,?,?)""",
                    (project_id, i["name"], i["quantity"], i["price"], i["item_sum"]))
                # запам'ятовуємо новий матеріал та його ціну
                c.execute("INSERT OR IGNORE INTO materials (name) VALUES (?)", (i["name"],))
                if i["price"] > 0:
                    c.execute("UPDATE materials SET price = ? WHERE name = ?",
                              (i["price"], i["name"]))
        return project_id

    def delete_project(self, project_id):
        with self.connect() as c:
            c.execute("DELETE FROM project_items WHERE project_id = ?", (project_id,))
            c.execute("DELETE FROM projects WHERE id = ?", (project_id,))