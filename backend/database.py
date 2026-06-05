"""
数据库配置模块

负责：
- 创建 SQLAlchemy 引擎和会话工厂
- 提供 FastAPI 依赖注入函数 get_db()
- 所有 ORM 模型的基类 Base

数据库文件位置：backend/checklist.db（SQLite 单文件）
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ========== 数据库连接配置 ==========
# 优先使用环境变量，未设置则用本文件同目录下的 checklist.db
# 使用 __file__ 绝对路径，确保不管从哪个目录启动都能找到同一个库文件
_DB_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_DB = os.path.join(_DB_DIR, "checklist.db")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_DEFAULT_DB}")

# 创建数据库引擎
# connect_args={"check_same_thread": False} 是 SQLite 必须的：
# 允许同一个连接在不同线程中使用（FastAPI 默认多线程处理请求）
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True,
)

# 启用 WAL 模式：允许并发读写，大幅减少 "database is locked" 错误
from sqlalchemy import event
@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

# 会话工厂：每次调用 SessionLocal() 创建一个新的数据库会话
# autocommit=False: 不自动提交，需要手动 db.commit()
# autoflush=False: 不自动刷新，手动控制何时将变更同步到数据库
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ORM 基类：所有模型类（Chip, ChecklistItem 等）都继承自 Base
Base = declarative_base()


# ========== FastAPI 依赖注入 ==========
def get_db():
    """
    FastAPI 依赖注入函数，为每个请求提供独立的数据库会话

    用法（在路由函数参数中）：
        @router.get("/xxx")
        def some_endpoint(db: Session = Depends(get_db)):
            ...

    请求结束时自动关闭会话，无论是否发生异常。
    """
    db = SessionLocal()          # 创建新会话
    try:
        yield db                 # 交给路由函数使用
    finally:
        db.close()               # 请求结束后关闭会话，归还连接到连接池
