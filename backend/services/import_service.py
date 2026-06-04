"""
导入业务逻辑层

职责：触发从 Excel 文件重新导入数据库
被 routes/import_.py 的路由函数调用

函数：
    reimport_from_excel() — 调用项目根目录的 excel_to_db.py 执行全量导入
"""

import os
import sys


def reimport_from_excel() -> None:
    """
    触发从 Excel 重新导入数据库

    工作流程：
    1. 计算项目根目录路径（backend/../）
    2. 将根目录加入 Python 模块搜索路径
    3. 动态导入 excel_to_db.import_all 并执行

    注意：
    - 此操作会清空数据库所有旧数据
    - Excel 文件应放在项目根目录的 excel/ 目录下
    - 图片会提取到 static/images/{芯片名}/{年月}/ 下
    """
    # 找到项目根目录：backend/ 的上级目录
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    project_root = os.path.join(backend_dir, "..")
    project_root = os.path.abspath(project_root)

    # 确保项目根目录在 sys.path 中，否则 import excel_to_db 会失败
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    # 动态导入（避免顶层 import 时的路径问题）
    from excel_to_db import import_all
    import_all()
