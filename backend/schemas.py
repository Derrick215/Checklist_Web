"""
Pydantic 数据模型（请求/响应结构定义）

这些 Schema 用于：
1. FastAPI 自动校验请求体（如果格式不对，自动返回 422 错误）
2. FastAPI 自动生成 Swagger 文档（/docs 页面）
3. IDE 类型提示

与 models.py 的区别：
- models.py: 数据库表结构（ORM → SQLite）
- schemas.py: 接口数据结构（Pydantic → JSON 校验）
"""

from pydantic import BaseModel, Field
from typing import Optional


# ==============================
# 认证相关 Schema
# ==============================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str
    password: str


class TokenResponse(BaseModel):
    """登录成功返回的令牌"""
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class UserCreate(BaseModel):
    """创建用户（管理员专用）"""
    username: str
    password: str
    role: str = "customer"


class UserInfo(BaseModel):
    """用户信息"""
    id: int
    username: str
    role: str
    created_at: str = ""


# ==============================
# 审查项相关 Schema
# ==============================

class ItemCreate(BaseModel):
    """
    创建审查项 的请求体

    前端 POST /api/items 时发送的 JSON 格式：
    {
        "category_id": 1,
        "code": "PWR-001",
        "item_name": "电源电压检查",
        ...
    }
    """
    category_id: int                       # 所属分类 ID（必填，前端从分类下拉选中）
    code: str = ""                         # 编码
    item_name: str = ""                    # 名称
    module: str = ""                       # 模块
    priority: str = ""                     # 优先级
    item_type: str = ""                    # 类型
    version: str = ""                      # 版本
    detail_desc: str = ""                  # 详细描述
    pin_desc: str = ""                     # 引脚描述
    reference_doc: str = ""                # 参考文档
    item_date: str = ""                    # 日期
    images: list[str] = []                 # 图片文件名数组，如 ["img1.png", "img2.png"]
    extra_fields: str = ""                 # 扩展字段（JSON 字符串）
    sort_order: int = 0                    # 排序号


class ItemUpdate(BaseModel):
    """
    更新审查项 的请求体

    所有字段都是 Optional（可选），前端只需要传要修改的字段。
    例如只改优先级：{"priority": "high"}  — 其他字段保持不变。
    """
    code: Optional[str] = None
    item_name: Optional[str] = None
    module: Optional[str] = None
    priority: Optional[str] = None
    item_type: Optional[str] = None
    version: Optional[str] = None
    detail_desc: Optional[str] = None
    pin_desc: Optional[str] = None
    reference_doc: Optional[str] = None
    item_date: Optional[str] = None
    images: Optional[list[str]] = None
    extra_fields: Optional[str] = None
    sort_order: Optional[int] = None
    category_id: Optional[int] = None     # 可移动到另一个分类


class BatchSortEntry(BaseModel):
    """
    批量排序 的单条记录
    包含审查项 ID 和新的排序号
    """
    id: int                               # 审查项 ID
    sort_order: int = 0                   # 新排序号


class BatchSortRequest(BaseModel):
    """
    批量排序 的完整请求体

    前端拖拽排序后，把整个列表的新顺序一次性发给后端：
    {
        "items": [
            {"id": 1, "sort_order": 0},
            {"id": 3, "sort_order": 1},
            {"id": 2, "sort_order": 2}
        ]
    }
    """
    items: list[BatchSortEntry]


# ==============================
# 芯片相关 Schema
# ==============================

class ChipCreate(BaseModel):
    """
    创建芯片 的请求体
    """
    name: str = ""                        # 芯片短名（如 "YTM32B1HA01"）
    full_name: str = ""                   # 芯片全名
    version: str = ""                     # 版本号
    publish_date: str = ""                # 发布日期
    declaration: str = ""                 # 声明


class ChipUpdate(BaseModel):
    """
    更新芯片 的请求体
    所有字段可选，只传要修改的字段即可。
    """
    name: Optional[str] = None
    full_name: Optional[str] = None
    version: Optional[str] = None
    publish_date: Optional[str] = None
    declaration: Optional[str] = None


# ==============================
# 修订历史相关 Schema
# ==============================

class RevisionCreate(BaseModel):
    """创建修订记录"""
    chip_id: int
    version: str = ""
    rev_date: str = ""
    changes: str = ""


class RevisionUpdate(BaseModel):
    """更新修订记录（所有字段可选）"""
    version: Optional[str] = None
    rev_date: Optional[str] = None
    changes: Optional[str] = None
