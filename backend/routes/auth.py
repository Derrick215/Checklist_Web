"""
认证与用户管理 API

端点：
    POST /api/auth/login       — 登录
    POST /api/auth/register    — 注册用户（管理员专用）
    GET  /api/auth/users       — 列出所有用户（管理员专用）
    DELETE /api/auth/users/{id} — 删除用户（管理员专用）
    GET  /api/auth/me          — 获取当前登录用户信息
"""

import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from database import get_db
from models import User
from schemas import LoginRequest, TokenResponse, UserCreate, UserInfo
from auth import hash_password, verify_password, create_access_token, require_login, require_role

logger = logging.getLogger("checklist.auth")
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
@limiter.limit("10/minute")
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """
    用户登录

    验证用户名和密码，返回 JWT 令牌。
    令牌有效期 24 小时，前端需存储并在后续请求中携带。
    限制: 每 IP 每分钟最多 10 次尝试。
    """
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        logger.warning("Login failed for user: %s (IP: %s)", data.username, get_remote_address(request))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    logger.info("Login success: %s", user.username)
    return TokenResponse(
        access_token=create_access_token(user.username, user.role),
        username=user.username,
        role=user.role,
    )


@router.post("/register")
def register(data: UserCreate, db: Session = Depends(get_db), _admin: User = Depends(require_role("admin"))):
    """
    注册新用户（仅管理员可操作）

    用户名必须唯一，密码会被 bcrypt 哈希后存入数据库。
    不会存明文密码。
    """
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        role=data.role,
        created_at=datetime.now().strftime("%Y.%m.%d %H:%M"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username, "role": user.role}


@router.get("/users")
def list_users(db: Session = Depends(get_db), _admin: User = Depends(require_role("admin"))):
    """列出所有用户（仅管理员）"""
    users = db.query(User).order_by(User.id).all()
    return [
        UserInfo(id=u.id, username=u.username, role=u.role, created_at=u.created_at or "")
        for u in users
    ]


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_role("admin"))):
    """删除用户（仅管理员，不可删除自己）"""
    if user_id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能删除自己")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    db.delete(user)
    db.commit()
    return {"ok": True}


@router.get("/me")
def get_me(user: User = Depends(require_login)):
    """获取当前登录用户的信息"""
    return UserInfo(id=user.id, username=user.username, role=user.role, created_at=user.created_at or "")
