"""
评估相关 API 路由

职责：纯 HTTP 层处理 — 接收请求、调用 service、返回响应
数据库操作在 services/assessment_service.py 中

端点：
    POST   /api/assessments                    — 保存评估记录
    GET    /api/assessments/{id}               — 获取评估详情
    GET    /api/assessments/by-chip/{chip_id}  — 获取某芯片的所有评估记录
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Chip
from services.assessment_service import (
    save_assessment as svc_save_assessment,
    get_assessment as svc_get_assessment,
    list_assessments as svc_list_assessments,
)

router = APIRouter(prefix="/api/assessments", tags=["assessments"])


@router.post("")
def save_assessment(data: dict, db: Session = Depends(get_db)):
    """
    保存评估

    一次性保存评估头信息 + 所有评估结果明细。

    请求体示例：
    {
        "chip_id": 1,
        "customer_name": "客户A",
        "project_name": "项目X",
        "assessor": "张三",
        "results": [
            {"item_id": 1, "result": "pass", "notes": "符合要求"},
            {"item_id": 2, "result": "fail", "notes": "电压超出范围"}
        ]
    }
    """
    # 芯片存在性检查放在路由层（验证逻辑属于 HTTP 层的职责）
    chip = db.query(Chip).filter(Chip.id == data.get("chip_id")).first()
    if not chip:
        raise HTTPException(status_code=404, detail="Chip not found")
    assessment_id = svc_save_assessment(db, data)
    return {"id": assessment_id}


@router.get("/{assessment_id}")
def get_assessment(assessment_id: int, db: Session = Depends(get_db)):
    """
    获取单次评估的完整详情

    返回评估头信息 + 所有评估结果明细。
    """
    result = svc_get_assessment(db, assessment_id)
    if not result:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return result


@router.get("/by-chip/{chip_id}")
def list_assessments(chip_id: int, db: Session = Depends(get_db)):
    """
    获取某芯片的所有评估记录（不含结果明细）

    只返回摘要信息（客户、项目、评估人、状态），
    不含每条审查项的评估结果。
    """
    return svc_list_assessments(db, chip_id)
