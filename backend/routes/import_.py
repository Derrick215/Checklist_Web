"""
导入相关 API 路由

端点：
    POST /api/import/excel — 从 Excel 重新导入所有数据到数据库
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import User
from auth import require_role
from services.import_service import reimport_from_excel

router = APIRouter(prefix="/api/import", tags=["import"])


@router.post("/excel")
def import_excel(data: dict, db: Session = Depends(get_db), _user: User = Depends(require_role("admin", "fae"))):
    """
    从 Excel 文件重新导入数据（仅 admin / fae）

    会清空数据库所有旧数据，从 static/excel/ 目录下的 .xlsx 文件重新导入。
    操作不可逆，通常只在更新 checklist 时执行一次。
    """
    reimport_from_excel()
    return {"ok": True, "message": "Re-imported from Excel files"}
