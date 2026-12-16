"""StudyMate backend. Graftcode Gateway exposes these static methods as MCP tools."""
import json
import os
import sqlite3
from datetime import date, timedelta

DB = os.getenv("STUDYMATE_DB", "study.db")


def _run(sql: str, args: tuple = ()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,"
                        " title TEXT, subject TEXT, due TEXT, done INTEGER DEFAULT 0)")
            cur = con.execute(sql, args)
            return [dict(r) for r in cur.fetchall()], cur.lastrowid, cur.rowcount
    finally:
        con.close()


class StudyMate:
    @staticmethod
    def add_task(title: str, subject: str, due_date: str) -> str:
        """Add a study task. due_date is YYYY-MM-DD."""
        date.fromisoformat(due_date)
        _, task_id, _ = _run("INSERT INTO tasks(title,subject,due) VALUES(?,?,?)",
                             (title, subject, due_date))
        return f"Added task #{task_id}: {title} ({subject}), due {due_date}"

    @staticmethod
    def list_tasks() -> str:
        """List pending tasks, earliest deadline first, as JSON."""
        rows, _, _ = _run("SELECT id,title,subject,due FROM tasks WHERE done=0 ORDER BY due")
        return json.dumps(rows)

    @staticmethod
    def complete_task(task_id: int) -> str:
        """Mark a task as done."""
        _, _, count = _run("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
        return "Marked done" if count else "No task with that id"

    @staticmethod
    def make_study_plan(topics: str, exam_date: str) -> str:
        """Spread comma-separated topics over the days from today until the exam (YYYY-MM-DD)."""
        days = (date.fromisoformat(exam_date) - date.today()).days
        items = [t.strip() for t in topics.split(",") if t.strip()]
        if days < 1 or not items:
            return "Need at least one topic and a future exam date"
        plan = {}
        for i, topic in enumerate(items):
            day = date.today() + timedelta(days=i * days // len(items))
            plan.setdefault(day.isoformat(), []).append(topic)
        return json.dumps(plan)
