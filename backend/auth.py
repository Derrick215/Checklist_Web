"""
认证与授权模块

提供：
1. 密码哈希（bcrypt）
2. JWT 令牌生成与校验
3. get_current_user — 解析请求中的 Bearer token，返回当前登录用户
4. require_role  — 按角色限制访问（admin / fae / customer）
"""

import os
import logging
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import JWTError, jwt

from database import get_db
from models import User

logger = logging.getLogger("checklist.auth")

# ========== 配置 ==========
SECRET_KEY = os.getenv("JWT_SECRET", "")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

# 启动时校验：没有密钥则无法签发/验证 token
if not SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET 环境变量未设置！\n"
        "  方式1: 复制 .env.example 为 .env 并修改密钥\n"
        "  方式2: 设置系统环境变量 JWT_SECRET=<你的密钥>\n"
        "  生成随机密钥: python -c \"import secrets; print(secrets.token_hex(32))\""
    )

# ========== 密码哈希 ==========
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ========== HTTP Bearer 认证方案 ==========
# 自动从请求头 Authorization: Bearer <token> 中提取 token
bearer_scheme = HTTPBearer(auto_error=False)  # auto_error=False：允许未登录用户访问公开接口


def hash_password(password: str) -> str:
    """明文密码 → bcrypt 哈希"""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """验证明文密码是否与哈希匹配"""
    return pwd_context.verify(plain, hashed)


def create_access_token(username: str, role: str) -> str:
    """
    生成 JWT 令牌

    payload 内容：
        sub:  用户名
        role: 角色
        exp:  过期时间（24 小时后）
    """
    expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """
    从 JWT token 解析当前登录用户

    如果请求不带 token，返回 None（允许未登录访问）。
    如果 token 无效或用户不存在，返回 None。
    调用方可以根据返回值是否为 None 判断是否已登录。
    """
    if credentials is None:
        return None
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
    except JWTError:
        return None

    user = db.query(User).filter(User.username == username).first()
    return user


def require_login(user: User | None = Depends(get_current_user)) -> User:
    """要求用户必须登录，否则返回 401"""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先登录")
    return user


def require_role(*roles: str):
    """
    要求用户必须具备指定角色之一

    用法：
        @router.get("/admin")
        def admin_endpoint(user: User = Depends(require_role("admin"))):
            ...

        @router.post("/items")
        def write_endpoint(user: User = Depends(require_role("admin", "fae"))):
            ...

    先调用 require_login 确保已登录，再检查角色。
    """
    def checker(user: User = Depends(require_login)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="权限不足")
        return user
    return checker
