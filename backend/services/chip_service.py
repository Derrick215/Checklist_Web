"""
芯片业务逻辑层

职责：所有芯片相关的数据库查询和数据组装
被 routes/chips.py 的路由函数调用

函数：
    list_chips()          — 获取芯片列表（含分类数/审查项数统计）
    get_chip_checklist()  — 获取完整审查清单（芯片→分类→审查项 三层嵌套）
    create_chip()         — 创建芯片
    update_chip()         — 更新芯片
    publish_chip()        — 发布芯片（draft→published）
"""

from sqlalchemy.orm import Session
from models import Chip, ChecklistCategory, ChecklistItem
from schemas import ChipCreate, ChipUpdate


def list_chips(db: Session) -> list[dict]:
    """
    获取所有芯片列表（含统计）

    遍历所有芯片，为每个芯片统计：
    - category_count: 该芯片下有多少个分类
    - item_count: 该芯片下有多少条审查项

    返回结构：
    [
        {
            "id": 1,
            "name": "YTM32B1HA01",         # 芯片短名（显示用）
            "full_name": "...",            # 芯片全称
            "version": "1.0",              # 版本号
            "publish_date": "2026-05-19",  # 发布日期
            "category_count": 5,           # 分类数量
            "item_count": 120,             # 审查项总数
        },
        ...
    ]
    """
    chips = db.query(Chip).all()
    result = []
    for c in chips:
        # 统计该芯片下的分类数量
        cat_count = db.query(ChecklistCategory).filter(
            ChecklistCategory.chip_id == c.id
        ).count()

        # 统计该芯片下的审查项总数
        # JOIN checklist_categories 是因为 items 直接属于 category，不直接属于 chip
        item_count = db.query(ChecklistItem).join(ChecklistCategory).filter(
            ChecklistCategory.chip_id == c.id
        ).count()

        result.append({
            "id": c.id,
            "name": c.name,
            "full_name": c.full_name,
            "version": c.version,
            "publish_date": c.publish_date,
            "category_count": cat_count,
            "item_count": item_count,
        })
    return result


def get_chip_checklist(
    db: Session,
    chip_id: int,
    preview: bool = False,
    search: str = "",
    priority: str = "",
) -> dict | None:
    """
    获取芯片的完整审查清单（三层树形结构）

    参数：
        chip_id:  芯片 ID
        preview:  是否预览模式。False=只显示已发布的审查项，True=也显示草稿
        search:   搜索关键词，在编码/名称/模块/描述中模糊匹配
        priority: 按优先级筛选（"high"/"medium"/"low"）

    返回结构（芯片 → 分类 → 审查项 三层嵌套）：
    {
        "id": 1,
        "name": "YTM32B1HA01",
        "full_name": "...",
        "version": "1.0",
        "publish_date": "...",
        "declaration": "...",
        "categories": [
            {
                "id": 1,
                "name": "电源管理",
                "sort_order": 0,
                "items": [
                    {
                        "id": 1,
                        "code": "PWR-001",
                        "item_name": "电源电压检查",
                        "module": "电源",
                        "priority": "high",
                        "item_type": "check",
                        "version": "1.0",
                        "detail_desc": "...",
                        "pin_desc": "...",
                        "reference_doc": "...",
                        "item_date": "2026-05",
                        "images": ["img1.png", "img2.png"],   # 已从逗号字符串拆分为数组
                        "extra_fields": "...",
                        "sort_order": 0,
                        "status": "published",
                    },
                    ...
                ],
            },
            ...
        ],
        "revisions": [...]  # 修订历史
    }
    """
    # 第一步：查芯片
    chip = db.query(Chip).filter(Chip.id == chip_id).first()
    if not chip:
        return None    # 芯片不存在，返回 None → 路由层返回 404

    # 第二步：查该芯片下的所有分类（按 sort_order 排序）
    categories = db.query(ChecklistCategory).filter(
        ChecklistCategory.chip_id == chip_id
    ).order_by(ChecklistCategory.sort_order).all()

    # 第三步：组装返回数据
    result = {
        "id": chip.id,
        "name": chip.name,
        "full_name": chip.full_name,
        "version": chip.version,
        "publish_date": chip.publish_date,
        "declaration": chip.declaration,
        "categories": [],
    }

    # 第四步：遍历每个分类，加载其下的审查项
    for cat in categories:
        # 构建审查项查询
        query = db.query(ChecklistItem).filter(
            ChecklistItem.category_id == cat.id
        )

        # 非预览模式：只显示已发布的审查项（status='published' 或 NULL 兼容旧数据）
        if not preview:
            query = query.filter(
                (ChecklistItem.status == "published") | (ChecklistItem.status == None)
            )

        # 搜索过滤：在编码、名称、模块、描述中模糊匹配
        if search:
            kw = f"%{search}%"
            query = query.filter(
                (ChecklistItem.code.ilike(kw)) |
                (ChecklistItem.item_name.ilike(kw)) |
                (ChecklistItem.module.ilike(kw)) |
                (ChecklistItem.detail_desc.ilike(kw))
            )

        # 优先级过滤
        if priority:
            query = query.filter(ChecklistItem.priority == priority)

        # 排序后查询
        items = query.order_by(ChecklistItem.sort_order).all()

        # 组装分类节点（含审查项列表）
        result["categories"].append({
            "id": cat.id,
            "name": cat.name,
            "sort_order": cat.sort_order,
            "items": [{
                "id": item.id,
                "code": item.code,
                "item_name": item.item_name,
                "module": item.module,
                "priority": item.priority,
                "item_type": item.item_type,
                "version": item.version,
                "detail_desc": item.detail_desc,
                "pin_desc": item.pin_desc,
                "reference_doc": item.reference_doc,
                "item_date": item.item_date,
                "images": item.images.split(",") if item.images else [],  # 逗号字符串 → 数组
                "extra_fields": item.extra_fields,
                "sort_order": item.sort_order,
                "status": item.status or "published",                     # 兼容旧数据 NULL
            } for item in items],
        })

    # 第五步：加载修订历史
    result["revisions"] = [{
        "id": r.id,
        "version": r.version,
        "rev_date": r.rev_date,
        "changes": r.changes,
    } for r in chip.revisions]

    return result


def create_chip(db: Session, data: ChipCreate) -> Chip:
    """
    创建新芯片

    参数：
        data: Pydantic 校验后的 ChipCreate 对象

    返回：新创建的 Chip ORM 实例（含自动生成的 id）
    """
    chip = Chip(
        name=data.name,
        full_name=data.full_name,
        version=data.version,
        publish_date=data.publish_date,
        declaration=data.declaration,
    )
    db.add(chip)       # 加入会话
    db.commit()        # 提交到数据库
    db.refresh(chip)   # 刷新以获取数据库生成的 id
    return chip


def update_chip(db: Session, chip_id: int, data: ChipUpdate) -> Chip | None:
    """
    更新芯片信息

    只更新请求体中实际传了的字段（model_dump(exclude_unset=True) 会排除未设置的字段）。

    参数：
        chip_id: 要更新的芯片 ID
        data:    Pydantic 校验后的 ChipUpdate 对象（所有字段 Optional）

    返回：更新后的 Chip 实例，如果芯片不存在返回 None
    """
    chip = db.query(Chip).filter(Chip.id == chip_id).first()
    if not chip:
        return None

    # exclude_unset=True: 只获取前端实际传了的字段，未传的不更新
    fields = data.model_dump(exclude_unset=True)
    for name, value in fields.items():
        setattr(chip, name, value)   # 动态设置属性：chip.name = "新名称"

    db.commit()
    return chip


def publish_chip(db: Session, chip_id: int) -> int:
    """
    发布芯片：将该芯片下所有草稿项改为已发布

    工作流程：
    1. 查出该芯片下所有 status='draft' 的审查项
    2. 逐一改为 'published'
    3. 提交

    返回：被发布的审查项数量
    """
    # JOIN checklist_categories 是为了通过 chip_id 筛选
    # 因为 ChecklistItem 只直接关联 category_id，不直接关联 chip_id
    items = db.query(ChecklistItem).join(ChecklistCategory).filter(
        ChecklistCategory.chip_id == chip_id,
        ChecklistItem.status == "draft",
    ).all()

    count = len(items)
    for item in items:
        item.status = "published"
    db.commit()
    return count
