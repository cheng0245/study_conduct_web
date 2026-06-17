"""
fastapi-data-api M1 v2: 对比学习版

这个文件是 scorecard_upload_server.py 的 FastAPI 简化重写版。
看完你应该能理解：框架帮你省掉了 90% 的样板代码。

=== 原始版 (http.server) 你要手写的东西 ===
- 自己解析 URL 路径 (do_GET / do_POST / do_PATCH)
- 自己解析 multipart/form-data（文件上传）
- 自己拼 JSON 响应头
- 自己管理线程
- 自己写路由分发

=== FastAPI 版 ===
- @app.get("/api/hello")   -> 一行装饰器搞定路由
- UploadFile              -> 自动解析文件上传
- Pydantic models          -> 自动校验、序列化
- uvicorn                  -> 自动处理并发、热重载
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
import sqlite3
from datetime import datetime
from pathlib import Path

# ── 初始化 ──────────────────────────────────────────
app = FastAPI(title="FastAPI Data API", version="0.2.0")

DB_PATH = Path(__file__).parent / "data" / "scores.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# ── Pydantic 数据模型（自动校验 + 序列化）────────
class StudentScore(BaseModel):
    student_name: str
    student_id: str
    category: str
    score: float
    notes: Optional[str] = ""

class ReviewRecord(BaseModel):
    id: Optional[str] = None
    student_name: str
    category: str
    raw_text: str
    extracted_score: Optional[float] = None
    review_status: str = "pending"
    created_at: Optional[str] = None

# ── 数据库初始化 ───────────────────────────────────
def init_db():
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                id TEXT PRIMARY KEY,
                student_name TEXT NOT NULL,
                student_id TEXT NOT NULL,
                category TEXT NOT NULL,
                score REAL NOT NULL,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                student_name TEXT NOT NULL,
                category TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                extracted_score REAL,
                review_status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

init_db()

# ── 路由 ───────────────────────────────────────────
@app.get("/api/hello")
def hello():
    return {"status": "running", "message": "FastAPI Data API v0.2.0"}

@app.post("/api/scores")
def create_score(score: StudentScore):
    score_id = uuid.uuid4().hex[:12]
    now = datetime.now().isoformat(timespec="seconds")
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute(
            "INSERT INTO scores VALUES (?, ?, ?, ?, ?, ?, ?)",
            (score_id, score.student_name, score.student_id,
             score.category, score.score, score.notes or "", now)
        )
        conn.commit()
    return {"ok": True, "id": score_id}

@app.get("/api/scores")
def list_scores():
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM scores ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]

@app.get("/api/scores/{student_id}")
def get_student_scores(student_id: str):
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM scores WHERE student_id = ? ORDER BY created_at DESC",
            (student_id,)
        ).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="学生不存在")
    return [dict(row) for row in rows]

@app.post("/api/ocr")
def ocr_upload(
    file: UploadFile = File(...),
    student_name: str = Form(...),
    category: str = Form(...)
):
    """模拟 OCR 识别接口：接收图片 + 表单字段，返回提取的文本"""
    content = file.file.read()
    file_size = len(content)
    # 实际项目里这里会调用 RapidOCR / PaddleOCR
    # raw_text = ocr_engine.recognize(content)
    return {
        "ok": True,
        "filename": file.filename,
        "file_size": file_size,
        "student_name": student_name,
        "category": category,
        "raw_text": f"[模拟OCR结果] 从 {file.filename} 中提取的文本...",
        "confidence": 0.95,
    }

@app.post("/api/reviews")
def create_review(record: ReviewRecord):
    record_id = uuid.uuid4().hex[:12]
    now = datetime.now().isoformat(timespec="seconds")
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute(
            "INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record_id, record.student_name, record.category,
             record.raw_text, record.extracted_score,
             record.review_status, now)
        )
        conn.commit()
    return {"ok": True, "id": record_id}

@app.get("/api/reviews")
def list_reviews():
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM reviews ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]

@app.patch("/api/reviews/{record_id}")
def update_review(record_id: str, status: str = "approved"):
    with sqlite3.connect(str(DB_PATH)) as conn:
        cursor = conn.execute(
            "UPDATE reviews SET review_status = ? WHERE id = ?",
            (status, record_id)
        )
        conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True, "id": record_id, "status": status}
