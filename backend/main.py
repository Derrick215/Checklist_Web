"""
FastAPI 应用入口

启动方式：
    cd backend
    uvicorn main:app --reload --port 8000

访问：
    后端 API:      http://localhost:8000/api/{endpoint}
    Swagger 文档:  http://localhost:8000/docs
    健康检查:      http://localhost:8000/api/health

本文件职责：
1. 创建 FastAPI 应用实例
2. 启动时自动创建表 + 视图 + 迁移
3. 配置 CORS 跨域中间件
4. 注册路由（chips / items / assessments / import / auth）
5. 挂载静态文件服务（图片 / 字体）
6. 提供图片上传接口和健康检查接口
"""

import os
import logging
import secrets
from datetime import datetime, timezone

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text, inspect
from dotenv import load_dotenv

# 在一切之前加载 .env 文件
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

# ========== 日志配置 ==========
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("checklist")

from database import engine, Base
from routes.chips import router as chips_router
from routes.items import router as items_router
from routes.import_ import router as import_router
from routes.assessments import router as assessments_router
from routes.auth import router as auth_router


# ========== 启动初始化：自动建表 ==========
# create_all 只创建不存在的表（不会覆盖已有数据）
Base.metadata.create_all(bind=engine)

# ========== 启动初始化：数据库迁移 ==========
with engine.connect() as conn:
    inspector = inspect(engine)

    # ---- checklist_items: 兼容旧数据库，添加 status 字段 ----
    if "checklist_items" in inspector.get_table_names():
        cols = [c["name"] for c in inspector.get_columns("checklist_items")]
        if "status" not in cols:
            conn.execute(text("ALTER TABLE checklist_items ADD COLUMN status VARCHAR DEFAULT 'published'"))
            conn.commit()

    # ---- revision_history: 兼容旧数据库，添加 status 字段 ----
    if "revision_history" in inspector.get_table_names():
        cols = [c["name"] for c in inspector.get_columns("revision_history")]
        if "status" not in cols:
            conn.execute(text("ALTER TABLE revision_history ADD COLUMN status VARCHAR DEFAULT 'published'"))
            # 将已有的 NULL 状态更新为 published
            conn.execute(text("UPDATE revision_history SET status = 'published' WHERE status IS NULL"))
            conn.commit()

    # ---- 为已有表创建索引（兼容旧数据库） ----
    _indexes = [
        ("idx_category_chip", "checklist_categories", "chip_id"),
        ("idx_item_category", "checklist_items", "category_id"),
        ("idx_revision_chip", "revision_history", "chip_id"),
        ("idx_assessment_chip", "assessments", "chip_id"),
        ("idx_result_assessment", "assessment_results", "assessment_id"),
        ("idx_result_item", "assessment_results", "item_id"),
    ]
    existing_indexes = set()
    for table_name in inspector.get_table_names():
        for idx in inspector.get_indexes(table_name):
            existing_indexes.add(idx["name"])
    for idx_name, table, column in _indexes:
        if idx_name not in existing_indexes and table in inspector.get_table_names():
            try:
                conn.execute(text(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table} ({column})"))
                conn.commit()
                logger.info("Created index: %s on %s(%s)", idx_name, table, column)
            except Exception as exc:
                logger.warning("Failed to create index %s: %s", idx_name, exc)

# ========== 启动初始化：默认管理员账户 ==========
from sqlalchemy.orm import Session as DbSession
db_session = DbSession(bind=engine)
try:
    from models import User
    if not db_session.query(User).filter(User.username == "admin").first():
        from auth import hash_password
        admin_pw = os.getenv("ADMIN_DEFAULT_PASSWORD", "")
        if not admin_pw:
            admin_pw = secrets.token_hex(8)
            logger.warning("ADMIN_DEFAULT_PASSWORD 未设置，生成随机密码: %s", admin_pw)
        admin_user = User(
            username="admin",
            password_hash=hash_password(admin_pw),
            role="admin",
            created_at=datetime.now(timezone.utc).strftime("%Y.%m.%d %H:%M"),
        )
        db_session.add(admin_user)
        db_session.commit()
        if os.getenv("ADMIN_DEFAULT_PASSWORD"):
            logger.info("默认管理员已创建: admin")
        else:
            logger.info("默认管理员已创建: admin / %s  ← 请记录此密码！", admin_pw)
finally:
    db_session.close()

# ========== 启动初始化：创建便利视图 ==========
# v_checklist_items 视图把 items + categories + chips 三表 JOIN，
# 让查询审查项时直接拿到 chip_name 和 category_name，不用再手动关联
with engine.connect() as conn:
    conn.execute(text("""
        CREATE VIEW IF NOT EXISTS v_checklist_items AS
        SELECT
            -- 审查项字段
            ci.id,
            ci.code,
            ci.item_name,
            ci.module,
            ci.priority,
            ci.item_type,
            ci.version,
            ci.detail_desc,
            ci.pin_desc,
            ci.reference_doc,
            ci.item_date,
            ci.images,
            ci.extra_fields,
            ci.sort_order,
            ci.status,
            -- 分类字段（JOIN 自 checklist_categories）
            cc.id          AS category_id,
            cc.name        AS category_name,
            -- 芯片字段（JOIN 自 chips）
            c.id           AS chip_id,
            c.name         AS chip_name,
            c.version      AS chip_version
        FROM checklist_items ci
        JOIN checklist_categories cc ON ci.category_id = cc.id
        JOIN chips c ON cc.chip_id = c.id
    """))
    conn.commit()


# ========== 创建 FastAPI 应用 ==========
app = FastAPI(title="Checklist API")

# ========== 全局异常处理 ==========
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """捕获所有未处理的异常，返回统一格式的错误响应，避免泄露内部细节"""
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )

# ========== 登录限流 ==========
# 每 IP 每分钟最多 10 次登录尝试
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ========== CORS 跨域配置 ==========
# 通过环境变量 CORS_ORIGINS 配置，逗号分隔
# 开发环境默认: http://localhost:5199,http://localhost:5173
_cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5199,http://localhost:5173")
ALLOWED_ORIGINS = [o.strip() for o in _cors_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 注册路由 ==========
# 把 4 个路由模块挂载到 app 上
app.include_router(auth_router)           # /api/auth/*
app.include_router(chips_router)          # /api/chips/*
app.include_router(items_router)          # /api/items/*
app.include_router(import_router)         # /api/import/*
app.include_router(assessments_router)    # /api/assessments/*

# ========== 静态文件服务 ==========
# 图片和字体文件不经过 API 逻辑，直接由 FastAPI 作为静态文件返回
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根目录

# 图片：前端通过 /api/images/{chip}/{year-month}/xxx.png 访问
images_dir = os.path.join(ROOT_DIR, "static", "images")
os.makedirs(images_dir, exist_ok=True)                                  # 确保目录存在
app.mount("/api/images", StaticFiles(directory=images_dir), name="images")

# 字体：前端通过 /api/fonts/xxx.ttf 访问
fonts_dir = os.path.join(ROOT_DIR, "static", "fonts")
os.makedirs(fonts_dir, exist_ok=True)
app.mount("/api/fonts", StaticFiles(directory=fonts_dir), name="fonts")


# ========== 图片上传接口 ==========
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB


@app.post("/api/upload-image/{chip_name}")
async def upload_image(chip_name: str, file: UploadFile = File(...)):
    """
    上传图片到指定芯片目录

    路径参数: chip_name — 芯片名（如 YTM32B1HA01）
    请求体:   file — 图片文件（multipart/form-data）

    返回:     {"filename": "xxx.png", "url": "/api/images/YTM32B1HA01/xxx.png"}
    """
    import re

    # --- 校验文件名 ---
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    # 防止路径穿越：只保留文件名部分
    safe_name = os.path.basename(file.filename)

    # 校验扩展名
    _, ext = os.path.splitext(safe_name)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {ext}，仅允许: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # 校验芯片名（只允许字母数字和下划线）
    if not re.match(r'^[A-Za-z0-9_\-]+$', chip_name):
        raise HTTPException(status_code=400, detail="无效的芯片名")

    # --- 校验文件大小 ---
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail=f"文件过大，最大允许 {MAX_UPLOAD_SIZE // 1024 // 1024}MB")

    # --- 保存文件 ---
    chip_dir = os.path.join(images_dir, chip_name)
    os.makedirs(chip_dir, exist_ok=True)

    file_path = os.path.join(chip_dir, safe_name)
    with open(file_path, "wb") as f:
        f.write(content)

    logger.info("Image uploaded: %s/%s (%d bytes)", chip_name, safe_name, len(content))

    return JSONResponse({
        "filename": safe_name,
        "url": f"/api/images/{chip_name}/{safe_name}",
    })


# ========== 健康检查 ==========
@app.get("/api/health")
def health():
    """
    健康检查接口

    用于监控/运维系统确认后端是否存活。
    GET /api/health → {"status": "ok"}
    """
    return {"status": "ok"}
