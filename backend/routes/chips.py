"""
芯片相关 API 路由

职责：纯 HTTP 层处理（接收请求、调用 service、返回响应）
不包含任何数据库操作 — 数据库操作都在 services/chip_service.py 中

端点：
    GET    /api/chips                    — 获取所有芯片列表
    GET    /api/chips/{id}/checklist     — 获取芯片的完整审查清单
    POST   /api/chips                    — 创建新芯片
    PUT    /api/chips/{id}               — 更新芯片信息
    POST   /api/chips/{id}/publish       — 发布芯片（草稿→正式发布）
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User
from schemas import ChipCreate, ChipUpdate, RevisionCreate, RevisionUpdate
from auth import require_login, require_role
from services.chip_service import (
    list_chips as svc_list_chips,
    get_chip_checklist as svc_get_chip_checklist,
    create_chip as svc_create_chip,
    update_chip as svc_update_chip,
    publish_chip as svc_publish_chip,
    create_revision as svc_create_revision,
    update_revision as svc_update_revision,
    delete_revision as svc_delete_revision,
    list_revisions as svc_list_revisions,
)

router = APIRouter(prefix="/api/chips", tags=["chips"])


@router.get("")
def list_chips(db: Session = Depends(get_db), _user: User = Depends(require_login)):
    """
    获取所有芯片列表（含分类数和审查项数统计）

    前端首页芯片卡片会调用这个接口获取列表。
    返回示例：
        [
            {"id": 1, "name": "YTM32B1HA01", "category_count": 5, "item_count": 120},
            ...
        ]
    """
    return svc_list_chips(db)


@router.get("/{chip_id}/checklist")
def get_chip_checklist(
    chip_id: int,
    preview: bool = False,
    search: str = "",
    priority: str = "",
    db: Session = Depends(get_db),
    _user: User = Depends(require_login),
):
    """
    获取芯片的完整审查清单

    这是最核心的接口，前端选中芯片后调用，返回三层嵌套结构：
    {
        "id": 1, "name": "YTM32B1HA01", ...
        "categories": [
            {
                "id": 1, "name": "电源管理",
                "items": [
                    {"id": 1, "code": "PWR-001", "item_name": "电压检查", ...}
                ]
            }
        ],
        "revisions": [...]
    }
    """
    result = svc_get_chip_checklist(db, chip_id, preview, search, priority)
    if not result:
        raise HTTPException(status_code=404, detail="Chip not found")
    return result


@router.post("")
def create_chip(data: ChipCreate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    创建新芯片

    请求体由 Pydantic (ChipCreate) 自动校验。
    返回新芯片的 id 和 name。
    """
    chip = svc_create_chip(db, data)
    return {"id": chip.id, "name": chip.name}


@router.put("/{chip_id}")
def update_chip(chip_id: int, data: ChipUpdate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    更新芯片信息

    只更新请求体中传了的字段（ChipUpdate 所有字段都是 Optional）。
    """
    chip = svc_update_chip(db, chip_id, data)
    if not chip:
        raise HTTPException(status_code=404, detail="Chip not found")
    return {"id": chip.id, "name": chip.name}


@router.post("/{chip_id}/publish")
def publish_chip(chip_id: int, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    发布芯片

    将该芯片下所有状态为 "draft"（草稿）的审查项改为 "published"（已发布），
    并同步更新芯片的发布日期为当天。
    返回发布的数量。
    """
    count = svc_publish_chip(db, chip_id)
    return {"ok": True, "published_count": count}


# ==============================
# 修订历史 API
# ==============================

@router.get("/{chip_id}/revisions")
def list_revisions(chip_id: int, db: Session = Depends(get_db), _user: User = Depends(require_login)):
    """获取芯片的修订历史列表（需登录）"""
    return svc_list_revisions(db, chip_id)


@router.post("/{chip_id}/revisions")
def create_revision(chip_id: int, data: RevisionCreate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """新增修订记录"""
    data.chip_id = chip_id
    rev = svc_create_revision(db, data)
    return {"id": rev.id}


@router.put("/revisions/{revision_id}")
def update_revision(revision_id: int, data: RevisionUpdate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """更新修订记录"""
    rev = svc_update_revision(db, revision_id, data)
    if not rev:
        raise HTTPException(status_code=404, detail="Revision not found")
    return {"id": rev.id}


@router.delete("/revisions/{revision_id}")
def delete_revision(revision_id: int, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """删除修订记录"""
    ok = svc_delete_revision(db, revision_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Revision not found")
    return {"ok": True}
