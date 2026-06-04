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
from schemas import ChipCreate, ChipUpdate
from services.chip_service import (
    list_chips as svc_list_chips,                # 别名加 svc_ 前缀，区分路由层
    get_chip_checklist as svc_get_chip_checklist,
    create_chip as svc_create_chip,
    update_chip as svc_update_chip,
    publish_chip as svc_publish_chip,
)

router = APIRouter(prefix="/api/chips", tags=["chips"])


@router.get("")
def list_chips(db: Session = Depends(get_db)):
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
    preview: bool = False,      # 是否预览模式（true=显示草稿，false=只显示已发布）
    search: str = "",           # 搜索关键词（模糊匹配编码/名称/模块/描述）
    priority: str = "",         # 按优先级筛选（high/medium/low）
    db: Session = Depends(get_db),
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
def create_chip(data: ChipCreate, db: Session = Depends(get_db)):
    """
    创建新芯片

    请求体由 Pydantic (ChipCreate) 自动校验。
    返回新芯片的 id 和 name。
    """
    chip = svc_create_chip(db, data)
    return {"id": chip.id, "name": chip.name}


@router.put("/{chip_id}")
def update_chip(chip_id: int, data: ChipUpdate, db: Session = Depends(get_db)):
    """
    更新芯片信息

    只更新请求体中传了的字段（ChipUpdate 所有字段都是 Optional）。
    """
    chip = svc_update_chip(db, chip_id, data)
    if not chip:
        raise HTTPException(status_code=404, detail="Chip not found")
    return {"id": chip.id, "name": chip.name}


@router.post("/{chip_id}/publish")
def publish_chip(chip_id: int, db: Session = Depends(get_db)):
    """
    发布芯片

    将该芯片下所有状态为 "draft"（草稿）的审查项改为 "published"（已发布）。
    返回发布的数量。
    """
    count = svc_publish_chip(db, chip_id)
    return {"ok": True, "published_count": count}
