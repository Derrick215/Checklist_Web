"""
审查项业务逻辑层

职责：所有审查项的增删改查操作
被 routes/items.py 的路由函数调用

函数：
    create_item()  — 新增审查项（默认状态为 draft）
    update_item()  — 更新审查项（更新后状态变为 draft）
    delete_item()  — 删除审查项
    batch_sort()   — 批量更新排序顺序
"""

from sqlalchemy.orm import Session
from models import ChecklistItem
from schemas import ItemCreate, ItemUpdate


def create_item(db: Session, data: ItemCreate) -> ChecklistItem:
    """
    新增审查项

    新审查项的状态固定为 "draft"（草稿），
    不会立即出现在公开发布的清单中，需要发布后才可见。

    参数：
        data: Pydantic 校验后的 ItemCreate 对象

    返回：新创建的 ChecklistItem ORM 实例
    """
    item = ChecklistItem(
        category_id=data.category_id,
        code=data.code,
        item_name=data.item_name,
        module=data.module,
        priority=data.priority,
        item_type=data.item_type,
        version=data.version,
        detail_desc=data.detail_desc,
        pin_desc=data.pin_desc,
        reference_doc=data.reference_doc,
        item_date=data.item_date,
        images=",".join(data.images),     # 数组 → 逗号分隔字符串，如 ["a.png","b.png"] → "a.png,b.png"
        extra_fields=data.extra_fields,
        sort_order=data.sort_order,
        status="draft",                   # 固定为草稿状态
    )
    db.add(item)
    db.commit()
    db.refresh(item)   # 刷新以获取数据库生成的 id
    return item


def update_item(db: Session, item_id: int, data: ItemUpdate) -> ChecklistItem | None:
    """
    更新审查项

    注意：
    1. 只更新前端传了的字段（exclude_unset=True），未传的不变
    2. images 字段特殊处理：数组需转为逗号分隔字符串存入数据库
    3. 更新后状态强制改为 "draft"，即使原来是 published

    参数：
        item_id: 要更新的审查项 ID
        data:    Pydantic 校验后的 ItemUpdate 对象

    返回：更新后的 ChecklistItem，不存在返回 None
    """
    item = db.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
    if not item:
        return None

    # 只获取实际传了的字段
    fields = data.model_dump(exclude_unset=True)
    for name, value in fields.items():
        if name == "images":
            # images 字段特殊处理：list → 逗号分隔字符串
            setattr(item, name, ",".join(value))
        else:
            setattr(item, name, value)

    item.status = "draft"   # 修改后必须重新发布才能出现在正式清单中
    db.commit()
    return item


def delete_item(db: Session, item_id: int) -> bool:
    """
    删除审查项（物理删除，不可恢复）

    返回：True=删除成功，False=审查项不存在
    """
    item = db.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
    if not item:
        return False
    db.delete(item)
    db.commit()
    return True


def batch_sort(db: Session, items: list) -> None:
    """
    批量更新审查项排序顺序

    前端拖拽排序后，把整个列表的新排序号一次性发送。
    遍历每条记录，更新其 sort_order 字段。

    参数：
        items: list[dict]，每项包含 {"id": 审查项ID, "sort_order": 新排序号}
    """
    for entry in items:
        item = db.query(ChecklistItem).filter(ChecklistItem.id == entry.id).first()
        if item:
            item.sort_order = entry.sort_order
    db.commit()
