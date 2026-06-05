"""
数据库 ORM 模型定义（共 6 个表）

表关系：
    Chip (芯片) ──1:N──> ChecklistCategory (审查分类) ──1:N──> ChecklistItem (审查项)
    Chip ──1:N──> RevisionHistory (修订历史)
    Chip ──1:N──> Assessment (评估记录) ──1:N──> AssessmentResult (评估结果)

数据层级：芯片 → 分类 → 审查项（三层树形结构）
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from database import Base


# ==============================
# 1. 芯片表
# ==============================
class Chip(Base):
    """
    芯片表 - 存储每个芯片的基本信息

    一个芯片下有多个分类（ChecklistCategory），
    每个分类下有多条审查项（ChecklistItem）。

    字段说明：
        name:        芯片型号短名，如 "YTM32B1HA01"
        full_name:   芯片完整名称，如 "YTM32B1HA01 32位MCU"
        version:     芯片版本号，如 "1.0"
        publish_date:发布日期
        declaration: 声明/备注信息
    """
    __tablename__ = "chips"

    id = Column(Integer, primary_key=True, autoincrement=True)   # 自增主键
    name = Column(String, nullable=False)                         # 芯片名（必填）
    full_name = Column(String)                                    # 芯片全称
    version = Column(String)                                      # 版本号
    publish_date = Column(String)                                 # 发布日期
    declaration = Column(Text)                                    # 声明文本（长文本）

    # 关联关系
    # cascade="all, delete-orphan": 删除芯片时，自动删除其下所有分类和修订记录
    categories = relationship("ChecklistCategory", back_populates="chip", cascade="all, delete-orphan")
    revisions = relationship("RevisionHistory", back_populates="chip", cascade="all, delete-orphan")


# ==============================
# 2. 审查分类表
# ==============================
class ChecklistCategory(Base):
    """
    审查分类表 - 每个芯片下的分类（如：电源、时钟、IO...）

    字段说明：
        chip_id:       外键 → chips.id，所属芯片
        name:          分类名称，如 "电源管理"
        sort_order:    排序序号（数字越小越靠前）
        custom_columns:自定义列配置（JSON 字符串）
    """
    __tablename__ = "checklist_categories"
    __table_args__ = (Index("idx_category_chip", "chip_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    chip_id = Column(Integer, ForeignKey("chips.id"), nullable=False)  # 外键关联到芯片
    name = Column(String, nullable=False)                              # 分类名（必填）
    sort_order = Column(Integer, default=0)                            # 排序号，默认 0
    custom_columns = Column(Text)                                      # JSON 格式的自定义列定义

    # 关联关系
    chip = relationship("Chip", back_populates="categories")           # 所属芯片
    items = relationship(
        "ChecklistItem",
        back_populates="category",
        cascade="all, delete-orphan",                                  # 删除分类时级联删除审查项
        order_by="ChecklistItem.sort_order",                           # 加载时按 sort_order 排序
    )


# ==============================
# 3. 审查项表（最核心的表）
# ==============================
class ChecklistItem(Base):
    """
    审查项表 - 每一条具体的审查内容

    字段说明：
        category_id:   外键 → checklist_categories.id，所属分类
        code:          编码，如 "PWR-001"
        item_name:     审查项名称
        module:        所属模块
        priority:      优先级（high/medium/low）
        item_type:     类型（check/info/...）
        version:       版本号
        detail_desc:   详细描述（长文本）
        pin_desc:      引脚描述（长文本）
        reference_doc: 参考文档（长文本）
        item_date:     日期
        images:        关联图片文件名，逗号分隔，如 "img1.png,img2.png"
        extra_fields:  扩展字段（JSON 字符串）
        sort_order:    排序序号
        status:        状态：draft（草稿）或 published（已发布）
    """
    __tablename__ = "checklist_items"
    __table_args__ = (Index("idx_item_category", "category_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("checklist_categories.id"), nullable=False)  # 外键 → 分类
    code = Column(String, nullable=False)       # 编码（必填）
    item_name = Column(String)                  # 审查项名称
    module = Column(String)                     # 模块
    priority = Column(String)                   # 优先级
    item_type = Column(String)                  # 类型
    version = Column(String)                    # 版本
    detail_desc = Column(Text)                  # 详细描述
    pin_desc = Column(Text)                     # 引脚描述
    reference_doc = Column(Text)                # 参考文档
    item_date = Column(String)                  # 日期
    images = Column(Text)                       # 图片列表（逗号分隔的文件名）
    extra_fields = Column(Text)                 # 扩展字段（JSON）
    sort_order = Column(Integer, default=0)     # 排序号
    status = Column(String, default="published")  # 状态：draft / published

    # 关联关系
    category = relationship("ChecklistCategory", back_populates="items")


# ==============================
# 4. 用户表
# ==============================
class User(Base):
    """
    用户表 - 存储登录账号和角色权限

    字段说明：
        username:      登录名（唯一）
        password_hash: bcrypt 密码哈希（非明文）
        role:          角色：admin（管理员）/ fae（FAE同事）/ customer（客户）
        created_at:    创建时间
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="customer")
    created_at = Column(String)


# ==============================
# 5. 修订历史表（原编号 4）
# ==============================
class RevisionHistory(Base):
    """
    修订历史表 - 记录芯片审查清单的每次修订

    字段说明：
        chip_id:  外键 → chips.id
        version:  修订版本号
        rev_date: 修订日期
        changes:  修订内容描述
        status:   状态：draft（草稿）或 published（已发布）
    """
    __tablename__ = "revision_history"
    __table_args__ = (Index("idx_revision_chip", "chip_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    chip_id = Column(Integer, ForeignKey("chips.id"), nullable=False)
    version = Column(String)
    rev_date = Column(String)
    changes = Column(Text)
    status = Column(String, default="draft")

    chip = relationship("Chip", back_populates="revisions")


# ==============================
# 6. 评估记录表（原编号 5）
# ==============================
class Assessment(Base):
    """
    评估记录表 - 存储每次对芯片的评估活动

    用于客户/项目对芯片审查项进行评估，记录通过/不通过的结果。

    字段说明：
        chip_id:       外键 → chips.id
        customer_name: 客户名称
        project_name:  项目名称
        assessor:      评估人
        status:        状态（draft / done）
    """
    __tablename__ = "assessments"
    __table_args__ = (Index("idx_assessment_chip", "chip_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    chip_id = Column(Integer, ForeignKey("chips.id"), nullable=False)
    customer_name = Column(String)
    project_name = Column(String)
    assessor = Column(String)
    status = Column(String, default="draft")

    chip = relationship("Chip")                                          # 所属芯片（只读引用）
    results = relationship(
        "AssessmentResult",
        back_populates="assessment",
        cascade="all, delete-orphan",                                    # 删除评估时级联删除结果
    )


# ==============================
# 7. 评估结果明细表（原编号 6）
# ==============================
class AssessmentResult(Base):
    """
    评估结果明细表 - 记录评估中每个审查项的通过/不通过结果

    字段说明：
        assessment_id: 外键 → assessments.id
        item_id:       外键 → checklist_items.id
        result:        评估结果（pending / pass / fail）
        notes:         备注
    """
    __tablename__ = "assessment_results"
    __table_args__ = (
        Index("idx_result_assessment", "assessment_id"),
        Index("idx_result_item", "item_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("checklist_items.id"), nullable=False)
    result = Column(String, default="pending")   # 默认待评估
    notes = Column(Text)

    assessment = relationship("Assessment", back_populates="results")
