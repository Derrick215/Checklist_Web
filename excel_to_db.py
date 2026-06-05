"""
Excel → SQLite 直导脚本

读取 checklist_excel/ 下所有 .xlsx，直接写入数据库。
弃用旧的 Excel → Markdown → DB 流程。

图片存储: checklist_md/images/{芯片型号}/{年}-{月}/

Usage:  python excel_to_db.py
"""

import os, sys, zipfile, re
import xml.etree.ElementTree as ET
import openpyxl
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ============================================================
# 配置
# ============================================================
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
EXCEL_DIR = os.path.join(PROJECT_ROOT, "checklist_excel")
IMAGES_ROOT = os.path.join(PROJECT_ROOT, "static", "images")
DB_PATH = os.path.join(PROJECT_ROOT, "backend", "checklist.db")

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


# ============================================================
# 辅助：Excel 图片位置提取（用 zipfile，因为 openpyxl 不支持 .xlsx 内图片导出）
# ============================================================
def get_image_positions(fpath):
    """
    解析 xlsx 内部的 drawing XML，返回:
        {sheet_index(1-based): {excel_row(1-based): [(col(1-based), image_filename), ...]}}
    """
    XDR = 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
    A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

    def findall_ns(elem, tag, ns):
        """标准 ElementTree 不支持 ns:tag 语法，手动拼接 {ns}tag"""
        return elem.findall(f'{{{ns}}}{tag}')

    def find_ns(elem, tag, ns):
        return elem.find(f'{{{ns}}}{tag}')

    result = {}

    with zipfile.ZipFile(fpath, 'r') as z:
        sheet_count = 1
        while f'xl/worksheets/_rels/sheet{sheet_count}.xml.rels' in z.namelist():
            sheet_count += 1
        sheet_count -= 1

        for sheet_idx in range(1, sheet_count + 1):
            rel_path = f'xl/worksheets/_rels/sheet{sheet_idx}.xml.rels'
            if rel_path not in z.namelist():
                continue

            rel_root = ET.fromstring(z.read(rel_path))
            drawing_rel = None
            drawing_ns = ''
            for rel_elem in rel_root:
                target = rel_elem.get('Target', '')
                if 'drawing' in target.lower():
                    drawing_rel = target
                    # 从 rel 类型中提取命名空间（用于查找元素）
                    rel_type = rel_elem.get('Type', '')
                    if 'drawing' in rel_type.lower():
                        drawing_ns = R
                    break

            if drawing_rel is None:
                continue

            # Resolve drawing path
            drawing_path = 'xl/worksheets/' + drawing_rel
            parts = drawing_path.replace('\\', '/').split('/')
            resolved = []
            for p in parts:
                if p == '..':
                    if resolved:
                        resolved.pop()
                else:
                    resolved.append(p)
            drawing_path = '/'.join(resolved)

            if drawing_path not in z.namelist():
                continue

            # Parse drawing rels
            d_dir = '/'.join(drawing_path.split('/')[:-1])
            d_name = drawing_path.split('/')[-1]
            d_rel_path = f'{d_dir}/_rels/{d_name}.rels'

            rid_to_img = {}
            if d_rel_path in z.namelist():
                d_rel_root = ET.fromstring(z.read(d_rel_path))
                for r in d_rel_root:
                    rid_to_img[r.get('Id')] = r.get('Target', '').split('/')[-1]

            # Parse drawing XML
            d_root = ET.fromstring(z.read(drawing_path))

            sheet_images = {}
            # 遍历所有锚点元素
            for anchor in findall_ns(d_root, 'twoCellAnchor', XDR) + \
                          findall_ns(d_root, 'oneCellAnchor', XDR):
                from_e = find_ns(anchor, 'from', XDR)
                if from_e is None:
                    continue
                col_e = find_ns(from_e, 'col', XDR)
                row_e = find_ns(from_e, 'row', XDR)
                if col_e is None or row_e is None:
                    continue
                col = int(col_e.text)
                row = int(row_e.text)

                # blip 嵌套在 pic > blipFill > blip 深层，需要用 iter() 递归查找
                rid = None
                for elem in anchor.iter():
                    if elem.tag == f'{{{A}}}blip':
                        rid = elem.get(f'{{{R}}}embed')
                        break

                img = rid_to_img.get(rid, f'unknown_{rid}')

                excel_row = row + 1
                excel_col = col + 1
                sheet_images.setdefault(excel_row, []).append((excel_col, img))

            if sheet_images:
                result[sheet_idx] = sheet_images

    return result


def extract_images(fpath, chip_name, year_month):
    """从 xlsx 中提取所有图片到 images/{chip}/（扁平存储）"""
    dest_dir = os.path.join(IMAGES_ROOT, chip_name)
    os.makedirs(dest_dir, exist_ok=True)

    extracted = []
    with zipfile.ZipFile(fpath, 'r') as z:
        for name in z.namelist():
            if name.startswith('xl/media/') and not name.endswith('/'):
                basename = os.path.basename(name)
                dest_path = os.path.join(dest_dir, basename)
                # 跳过已存在的
                if not os.path.exists(dest_path):
                    with z.open(name) as src, open(dest_path, 'wb') as dst:
                        dst.write(src.read())
                extracted.append(basename)

    # 清理 openpyxl 可能留下的 xl 目录
    xl_dir = os.path.join(dest_dir, 'xl')
    if os.path.exists(xl_dir):
        import shutil
        shutil.rmtree(xl_dir)

    return extracted


def parse_date(date_str):
    """从日期字符串提取年月，如 '2026.05.19' → ('2026-05', '2026.05.19')"""
    if not date_str:
        return 'unknown', ''
    # 尝试匹配 YYYY.MM.DD 或 YYYY-MM-DD
    m = re.match(r'(\d{4})[.\-/](\d{1,2})', date_str.strip())
    if m:
        return f"{m.group(1)}-{m.group(2).zfill(2)}", date_str.strip()
    return 'unknown', date_str.strip()


def extract_chip_model(fname):
    """从文件名提取芯片型号，如 'YTM32B1HA0x应用审查清单_V1.1.xlsx' → 'YTM32B1HA0x'"""
    # 匹配 YTM32B1xx0x 模式
    m = re.match(r'(YTM32B1\w{2,3}\d?x)', fname)
    if m:
        return m.group(1)
    # fallback: 取第一个下划线或中文前的部分
    return fname.split('应')[0] if '应' in fname else os.path.splitext(fname)[0]


# ============================================================
# 主逻辑：逐文件解析导入
# ============================================================
def import_all():
    # 添加 backend 目录到 path，解决 models.py 内部 from database import Base 的问题
    backend_dir = os.path.join(PROJECT_ROOT, "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    from database import Base
    from models import Chip, ChecklistCategory, ChecklistItem, RevisionHistory

    # ---------- 清空旧数据 ----------
    # 只清空芯片相关数据，不动 users 表（避免 admin 被删导致无法登录）
    print("清空旧芯片数据...")
    Base.metadata.create_all(engine)  # 确保表存在（幂等，不影响已有数据）

    db_temp = SessionLocal()
    db_temp.query(RevisionHistory).delete()
    db_temp.query(ChecklistItem).delete()
    db_temp.query(ChecklistCategory).delete()
    db_temp.query(Chip).delete()
    db_temp.commit()
    db_temp.close()

    db = SessionLocal()

    excel_files = sorted([
        f for f in os.listdir(EXCEL_DIR)
        if f.endswith('.xlsx') and not f.startswith('~$')
    ])
    print(f"找到 {len(excel_files)} 个 Excel 文件\n")

    for fname in excel_files:
        fpath = os.path.join(EXCEL_DIR, fname)
        chip_model = extract_chip_model(fname)
        print(f"===== {chip_model} ({fname}) =====")

        # ---- 用 openpyxl 读取文本 ----
        wb = openpyxl.load_workbook(fpath, data_only=True)
        sheet_names = wb.sheetnames

        # 找到各个 sheet
        cover_sheet = hw_sheet = app_sheet = rev_sheet = None
        for sn in sheet_names:
            if '封面' in sn:
                cover_sheet = sn
            elif '硬件' in sn:
                hw_sheet = sn
            elif '应用' in sn:
                app_sheet = sn
            elif '变更' in sn or '修订' in sn:
                rev_sheet = sn

        # ---- Sheet 1: 封面 ----
        ws = wb[cover_sheet] if cover_sheet else wb[sheet_names[0]]
        title = str(ws.cell(1, 1).value or '')
        # 去掉标题中可能的 "应用审查清单" 后缀
        version = str(ws.cell(2, 2).value or '')
        publish_date = str(ws.cell(3, 2).value or '')
        declaration = str(ws.cell(4, 2).value or '')
        full_name = title

        print(f"  芯片: {chip_model}  v{version}  {publish_date}")

        year_month, _ = parse_date(publish_date)

        # ---- 提取图片 ----
        extracted_imgs = extract_images(fpath, chip_model, year_month)
        print(f"  图片: {len(extracted_imgs)} 张 → images/{chip_model}/{year_month}/")

        # ---- 图片位置映射 ----
        img_positions = get_image_positions(fpath)

        # Sheet 索引：封面=1, 硬件=2, 应用=3（假设标准布局 + 封面）
        # 实际按名称匹配
        def get_sheet_index(wb, name):
            if name is None:
                return None
            for i, sn in enumerate(wb.sheetnames):
                if sn == name:
                    return i + 1
            return None

        hw_img_pos = img_positions.get(get_sheet_index(wb, hw_sheet) or 2, {})
        app_img_pos = img_positions.get(get_sheet_index(wb, app_sheet) or 3, {})

        # ---- 导入芯片 ----
        chip = Chip(
            name=chip_model,
            full_name=full_name,
            version=version,
            publish_date=publish_date,
            declaration=declaration,
        )
        db.add(chip)
        db.flush()

        hw_cat = ChecklistCategory(chip_id=chip.id, name="硬件设计审查清单", sort_order=0)
        app_cat = ChecklistCategory(chip_id=chip.id, name="应用审查清单", sort_order=1)
        db.add_all([hw_cat, app_cat])
        db.flush()

        # ---- Sheet 2: 硬件设计审查清单 ----
        def import_items(ws, category, img_map, item_type_label, ym):
            """从工作表逐行读取审查项，关联图片"""
            count = 0
            for row in range(2, ws.max_row + 1):
                code = str(ws.cell(row, 1).value or '').strip()
                if not code:
                    continue  # 跳过空行

                item_name = str(ws.cell(row, 2).value or '').strip()
                module = str(ws.cell(row, 3).value or '').strip()
                priority = str(ws.cell(row, 4).value or '').strip()
                item_type = str(ws.cell(row, 5).value or '').strip()
                ver = str(ws.cell(row, 6).value or '').strip()
                detail_desc = str(ws.cell(row, 7).value or '').strip()
                pin_desc = str(ws.cell(row, 8).value or '').strip() if item_type_label == '硬件' else ''
                reference_doc = str(ws.cell(row, 9).value or '').strip() if item_type_label == '硬件' else str(ws.cell(row, 8).value or '').strip()
                item_date = str(ws.cell(row, 10).value or '').strip() if item_type_label == '硬件' else str(ws.cell(row, 9).value or '').strip()

                # 获取该行图片（扁平存储，只存文件名）
                row_imgs = img_map.get(row, [])
                images_str = ','.join([img for _, img in sorted(row_imgs)])

                item = ChecklistItem(
                    category_id=category.id,
                    code=code,
                    item_name=item_name,
                    module=module,
                    priority=priority,
                    item_type=item_type or item_type_label,
                    version=ver,
                    detail_desc=detail_desc,
                    pin_desc=pin_desc,
                    reference_doc=reference_doc,
                    item_date=item_date,
                    images=images_str,
                    sort_order=count,
                    status='published',
                )
                db.add(item)
                count += 1
            return count

        if hw_sheet:
            hw_count = import_items(wb[hw_sheet], hw_cat, hw_img_pos, '硬件', year_month)
            print(f"  硬件审查: {hw_count} 项")
        else:
            print(f"  硬件审查: 未找到 Sheet（可用: {sheet_names}）")

        # ---- Sheet 3: 应用审查清单 ----
        if app_sheet:
            # 应用审查清单的列布局：A=序列, B=审查项, C=所属模块, D=审查等级, E=类型, F=版本, G=详细说明, H=参考资料, I=日期
            def import_app_items(ws, category, img_map, ym):
                count = 0
                for row in range(2, ws.max_row + 1):
                    code = str(ws.cell(row, 1).value or '').strip()
                    if not code:
                        continue

                    item_name = str(ws.cell(row, 2).value or '').strip()
                    module = str(ws.cell(row, 3).value or '').strip()
                    priority = str(ws.cell(row, 4).value or '').strip()
                    item_type = str(ws.cell(row, 5).value or '').strip()
                    ver = str(ws.cell(row, 6).value or '').strip()
                    detail_desc = str(ws.cell(row, 7).value or '').strip()
                    reference_doc = str(ws.cell(row, 8).value or '').strip()
                    item_date = str(ws.cell(row, 9).value or '').strip()

                    row_imgs = img_map.get(row, [])
                    images_str = ','.join([img for _, img in sorted(row_imgs)])

                    item = ChecklistItem(
                        category_id=category.id,
                        code=code,
                        item_name=item_name,
                        module=module,
                        priority=priority,
                        item_type=item_type or '应用审查',
                        version=ver,
                        detail_desc=detail_desc,
                        pin_desc='',
                        reference_doc=reference_doc,
                        item_date=item_date,
                        images=images_str,
                        sort_order=count,
                        status='published',
                    )
                    db.add(item)
                    count += 1
                return count

            app_count = import_app_items(wb[app_sheet], app_cat, app_img_pos, year_month)
            print(f"  应用审查: {app_count} 项")
        else:
            print(f"  应用审查: 未找到 Sheet")

        # ---- Sheet 4: 变更记录 ----
        if rev_sheet:
            ws_rev = wb[rev_sheet]
            rev_count = 0
            for row in range(2, ws_rev.max_row + 1):
                rv = str(ws_rev.cell(row, 1).value or '').strip()
                rd = str(ws_rev.cell(row, 2).value or '').strip()
                rc = str(ws_rev.cell(row, 3).value or '').strip()
                if not rv:
                    continue
                rev = RevisionHistory(chip_id=chip.id, version=rv, rev_date=rd, changes=rc)
                db.add(rev)
                rev_count += 1
            print(f"  变更记录: {rev_count} 条")

        wb.close()
        db.commit()
        # 刷新一下避免内存堆积
        db.expire_all()
        print()

    db.close()
    print("Done! 全部导入完成。")


if __name__ == "__main__":
    import_all()
