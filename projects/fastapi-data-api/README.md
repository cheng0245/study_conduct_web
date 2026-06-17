
# fastapi-data-api

M1 里程碑项目：数据查询 API 系统

## 版本迭代

### v0.2.0 (main_v2.py) — 对比学习版
基于学校项目 `scorecard_upload_server.py` 用 FastAPI 重写的简化版，展示了：
- `http.server` 手写后端 vs FastAPI 的代码量对比
- Pydantic 模型自动校验 + 序列化
- 文件上传接口（模拟 OCR）
- SQLite CRUD 完整链路
- 审核记录管理

### v0.1.0 (main.py) — 最小骨架
第一个运行起来的 FastAPI 接口

## 启动

```bash
# v0.2.0 完整版
pip install -r requirements.txt
uvicorn main_v2:app --reload

# v0.1.0 骨架版
uvicorn main:app --reload
```

## API 文档
启动后访问 http://localhost:8000/docs

## 接口列表 (v0.2.0)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/hello | 健康检查 |
| POST | /api/scores | 创建成绩 |
| GET | /api/scores | 查询所有成绩 |
| GET | /api/scores/{student_id} | 按学号查询 |
| POST | /api/ocr | 模拟 OCR 上传识别 |
| POST | /api/reviews | 提交审核记录 |
| GET | /api/reviews | 查询审核记录 |
| PATCH | /api/reviews/{record_id} | 更新审核状态 |

## 对比学习：http.server vs FastAPI

| 功能 | http.server 手写版 | FastAPI 版 |
|------|-------------------|-----------|
| 路由分发 | 30+ 行 if/elif | 1 行装饰器 |
| JSON 响应 | 6 行手动拼 header | 自动 |
| 文件上传 | 80+ 行手写解析 | `UploadFile` 一行 |
| 请求校验 | 手动 `isinstance` | Pydantic 自动 |
| API 文档 | 无 | /docs 自动生成 |
