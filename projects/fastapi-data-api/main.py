"""
学生成绩管理系统 - FastAPI Data API
M1 里程碑项目：数据查询 API 系统
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import sqlite3
from contextlib import contextmanager

app = FastAPI(title="Student Score API", version="0.2.0")

DB_PATH = "students.db"


# ============================================================
# 数据库层
# ============================================================

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                score REAL NOT NULL DEFAULT 0,
                grade TEXT DEFAULT ''
            )"""
        )
        conn.commit()


@app.on_event("startup")
def startup():
    init_db()


# ============================================================
# 数据模型
# ============================================================

class StudentCreate(BaseModel):
    name: str
    score: float

class StudentUpdate(BaseModel):
    name: Optional[str] = None
    score: Optional[float] = None

class StudentOut(BaseModel):
    id: int
    name: str
    score: float
    grade: str


def calc_grade(score: float) -> str:
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


# ============================================================
# API 路由
# ============================================================

@app.get("/api/hello")
def hello():
    return {"status": "running", "message": "Student Score API is live!"}


@app.get("/api/students", response_model=list[StudentOut])
def list_students():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM students ORDER BY score DESC").fetchall()
        return [dict(r) for r in rows]


@app.get("/api/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student not found")
        return dict(row)


@app.post("/api/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentCreate):
    if data.score < 0 or data.score > 100:
        raise HTTPException(status_code=400, detail="Score must be between 0 and 100")
    grade = calc_grade(data.score)
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO students (name, score, grade) VALUES (?, ?, ?)",
            (data.name, data.score, grade),
        )
        conn.commit()
        student_id = cursor.lastrowid
    return {"id": student_id, "name": data.name, "score": data.score, "grade": grade}


@app.put("/api/students/{student_id}", response_model=StudentOut)
def update_student(student_id: int, data: StudentUpdate):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student not found")

        name = data.name if data.name is not None else row["name"]
        score = data.score if data.score is not None else row["score"]

        if score < 0 or score > 100:
            raise HTTPException(status_code=400, detail="Score must be between 0 and 100")

        grade = calc_grade(score)
        conn.execute(
            "UPDATE students SET name = ?, score = ?, grade = ? WHERE id = ?",
            (name, score, grade, student_id),
        )
        conn.commit()

    return {"id": student_id, "name": name, "score": score, "grade": grade}


@app.delete("/api/students/{student_id}", status_code=204)
def delete_student(student_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student not found")
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()


@app.get("/api/stats")
def get_stats():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as cnt FROM students").fetchone()["cnt"]
        if total == 0:
            return {"total": 0, "avg_score": 0, "grade_distribution": {}}
        avg = conn.execute("SELECT AVG(score) as avg FROM students").fetchone()["avg"]
        dist = conn.execute(
            "SELECT grade, COUNT(*) as cnt FROM students GROUP BY grade"
        ).fetchall()
        return {
            "total": total,
            "avg_score": round(avg, 1),
            "grade_distribution": {r["grade"]: r["cnt"] for r in dist},
        }
