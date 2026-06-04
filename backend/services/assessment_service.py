"""
评估业务逻辑层

职责：评估记录的保存和查询
被 routes/assessments.py 的路由函数调用

评估流程：
1. 用户选择一个芯片，进入评估模式
2. 逐条审查项填写 pass/fail 结果
3. 提交时一次性保存 Assessment（头） + AssessmentResult[]（明细）

函数：
    save_assessment()   — 保存评估记录和结果明细
    get_assessment()    — 获取单次评估详情（含结果明细）
    list_assessments()  — 获取某芯片的所有评估记录摘要
"""

from sqlalchemy.orm import Session
from models import Assessment, AssessmentResult, Chip


def save_assessment(db: Session, data: dict) -> int:
    """
    保存评估记录（头 + 明细一次性写入）

    参数：
        data: 前端提交的 JSON dict，结构如下：
        {
            "chip_id": 1,
            "customer_name": "客户A",
            "project_name": "项目X",
            "assessor": "张三",
            "results": [
                {"item_id": 1, "result": "pass", "notes": "符合要求"},
                {"item_id": 2, "result": "fail", "notes": "电压超出范围"},
            ]
        }

    步骤：
    1. 先写入评估头（Assessment）
    2. db.flush() 立即获取 assessment.id（不提交事务）
    3. 遍历 results 数组，写入每个评估结果（AssessmentResult）
    4. db.commit() 一次性提交所有数据

    返回：新创建的 assessment ID
    """
    assessment = Assessment(
        chip_id=data["chip_id"],
        customer_name=data.get("customer_name", ""),
        project_name=data.get("project_name", ""),
        assessor=data.get("assessor", ""),
        status="done",                                    # 提交即完成
    )
    db.add(assessment)
    db.flush()   # 立即同步到数据库以获取 assessment.id，但不提交事务

    # 写入评估结果明细
    for r in data.get("results", []):
        result = AssessmentResult(
            assessment_id=assessment.id,                  # 使用刚生成的 assessment.id
            item_id=r["item_id"],
            result=r.get("result", "pending"),            # pending / pass / fail
            notes=r.get("notes", ""),
        )
        db.add(result)

    db.commit()    # 提交事务，正式写入数据库
    return assessment.id


def get_assessment(db: Session, assessment_id: int) -> dict | None:
    """
    获取单次评估的完整详情

    返回评估头 + 所有评估结果明细：
    {
        "id": 1,
        "chip_id": 1,
        "customer_name": "客户A",
        "project_name": "项目X",
        "assessor": "张三",
        "status": "done",
        "results": [
            {"item_id": 1, "result": "pass", "notes": "..."},
            ...
        ]
    }
    """
    a = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not a:
        return None

    return {
        "id": a.id,
        "chip_id": a.chip_id,
        "customer_name": a.customer_name,
        "project_name": a.project_name,
        "assessor": a.assessor,
        "status": a.status,
        "results": [{
            "item_id": r.item_id,
            "result": r.result,
            "notes": r.notes,
        } for r in a.results],     # 通过 ORM 关系 a.results 直接获取关联的 AssessmentResult
    }


def list_assessments(db: Session, chip_id: int) -> list[dict]:
    """
    获取某芯片的所有评估记录摘要（不含结果明细）

    按创建时间倒序（最新在前），只返回头信息：
    [
        {"id": 1, "chip_id": 1, "customer_name": "...", "assessor": "...", "status": "done"},
        ...
    ]

    用于前端评估列表页展示。
    """
    assessments = db.query(Assessment).filter(
        Assessment.chip_id == chip_id
    ).order_by(Assessment.id.desc()).all()   # id 越大越新，倒序排列

    return [{
        "id": a.id,
        "chip_id": a.chip_id,
        "customer_name": a.customer_name,
        "project_name": a.project_name,
        "assessor": a.assessor,
        "status": a.status,
    } for a in assessments]
