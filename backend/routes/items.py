"""
审查项相关 API 路由

职责：纯 HTTP 层处理 — 接收请求、调用 service、返回响应
数据库操作在 services/item_service.py 中

端点：
    POST   /api/items              — 新增审查项（状态为 draft）
    PUT    /api/items/{id}         — 更新审查项
    DELETE /api/items/{id}         — 删除审查项
    PUT    /api/items/batch-sort   — 批量更新排序（拖拽排序用）
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User
from auth import require_role
from schemas import ItemCreate, ItemUpdate, BatchSortRequest
from services.item_service import (
    create_item as svc_create_item,
    update_item as svc_update_item,
    delete_item as svc_delete_item,
    batch_sort as svc_batch_sort,
)

router = APIRouter(prefix="/api/items", tags=["items"])


@router.post("")
def create_item(data: ItemCreate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    新增审查项（仅 admin / fae）

    新创建的审查项状态默认为 "draft"（草稿），
    不会立刻出现在正式清单中，
    需要到芯片页面点击"发布"才会变为 published。
    """
    item = svc_create_item(db, data)
    return {"id": item.id}


@router.put("/{item_id}")
def update_item(item_id: int, data: ItemUpdate, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    更新审查项（仅 admin / fae）

    只更新传了的字段，未传的保持不变。
    更新后状态自动变为 "draft"，需要重新发布。
    """
    item = svc_update_item(db, item_id, data)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"id": item.id}


@router.delete("/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    删除审查项（仅 admin / fae）

    物理删除，直接从数据库中移除。
    """
    ok = svc_delete_item(db, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"ok": True}


@router.put("/batch-sort")
def batch_sort(data: BatchSortRequest, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    批量更新排序（仅 admin / fae）

    前端拖拽排序完成后，把整个列表的新排序号一次性提交：
    {
        "items": [
            {"id": 1, "sort_order": 0},
            {"id": 3, "sort_order": 1},
            {"id": 2, "sort_order": 2}
        ]
    }
    """
    svc_batch_sort(db, data.items)
    return {"ok": True}
