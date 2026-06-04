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
4. 注册路由（chips / items / assessments / import）
5. 挂载静态文件服务（图片 / 字体）
6. 提供图片上传接口和健康检查接口
"""

import os
from datetime import datetime
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text, inspect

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

# ========== 启动初始化：默认管理员账户 ==========
from sqlalchemy.orm import Session as DbSession
db_session = DbSession(bind=engine)
try:
    from models import User
    if not db_session.query(User).filter(User.username == "admin").first():
        from auth import hash_password
        admin_user = User(
            username="admin",
            password_hash=hash_password("admin123"),
            role="admin",
            created_at=datetime.now().strftime("%Y.%m.%d %H:%M"),
        )
        db_session.add(admin_user)
        db_session.commit()
        print("[OK] Created default admin: admin / admin123")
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

# ========== CORS 跨域配置 ==========
# 允许前端（localhost:5173）跨域访问后端（localhost:8000）
# 开发环境用 allow_origins=["*"] 允许所有来源
# 生产环境应改为具体的域名列表
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # 允许所有域名访问
    allow_credentials=True,       # 允许携带 Cookie
    allow_methods=["*"],          # 允许所有 HTTP 方法（GET/POST/PUT/DELETE...）
    allow_headers=["*"],          # 允许所有请求头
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
@app.post("/api/upload-image/{chip_name}")
async def upload_image(chip_name: str, file: UploadFile = File(...)):
    """
    上传图片到指定芯片目录

    路径参数: chip_name — 芯片名（如 YTM32B1HA01）
    请求体:   file — 图片文件（multipart/form-data）

    返回:     {"filename": "xxx.png", "url": "/api/images/YTM32B1HA01/xxx.png"}
    """
    chip_dir = os.path.join(images_dir, chip_name)
    os.makedirs(chip_dir, exist_ok=True)

    file_path = os.path.join(chip_dir, file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())

    return JSONResponse({
        "filename": file.filename,
        "url": f"/api/images/{chip_name}/{file.filename}",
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
