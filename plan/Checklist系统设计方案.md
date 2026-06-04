# Checklist Web 系统设计方案

## 1. 背景与目标

将云途半导体芯片应用审查清单（Excel）迁移为网页端系统，实现：
- 动态增删改查检查项，取代 Excel 手工维护
- 客户在线查看审查清单，逐项评估并导出报告
- FAE 更新内容实时生效
- 未来可集成参考手册检索 AI 对话框

## 2. 技术栈

| 层 | 方案 | 说明 |
|----|------|------|
| 前端 | React 18 + Ant Design 5 | 表格/表单组件丰富，中文支持好 |
| 后端 | Python FastAPI | 与已有 AI 检索工具一致，方便后续合并 |
| 数据库 | SQLite | 零配置部署，几百条数据完全够用 |
| 报告 | 前端生成 PDF | jsPDF 或浏览器打印，后端无依赖 |
| 部署 | 内网服务器 | 静态前端 + FastAPI 后端 |

## 3. 数据库设计

```sql
-- 芯片型号
CREATE TABLE chips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,           -- 如 YTM32B1HA0x
    full_name TEXT,               -- 如 YTM32B1HA0x系列MCU
    version TEXT,                 -- 如 V1.0
    publish_date TEXT,
    declaration TEXT,             -- 免责声明
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- 检查项分类（硬件审查清单 / 应用审查清单）
CREATE TABLE checklist_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chip_id INTEGER NOT NULL REFERENCES chips(id),
    name TEXT NOT NULL,           -- "硬件设计审查清单" 或 "应用审查清单"
    sort_order INTEGER DEFAULT 0
);

-- 检查项
CREATE TABLE checklist_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES checklist_categories(id),
    code TEXT NOT NULL,           -- 编号 H001001 / S503001
    item_name TEXT NOT NULL,      -- 审查项名称
    module TEXT,                  -- 所属模块：供电电源/GPIO/ADC...
    priority TEXT,                -- 必须 / 推荐
    item_type TEXT,               -- 硬件 / 应用审查 / SDK应用审查
    version TEXT,                 -- 条目版本
    detail_desc TEXT,             -- 详细说明（含 <br> 换行）
    pin_desc TEXT,                -- 关联PIN脚说明（仅硬件）
    reference_doc TEXT,           -- 参考资料
    item_date TEXT,               -- 日期
    images TEXT,                  -- 图片文件名（逗号分隔）
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- 修订记录
CREATE TABLE revision_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chip_id INTEGER NOT NULL REFERENCES chips(id),
    version TEXT,
    rev_date TEXT,
    changes TEXT                  -- 变更说明
);

-- 客户评估记录
CREATE TABLE assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chip_id INTEGER NOT NULL REFERENCES chips(id),
    customer_name TEXT,           -- 客户名称
    project_name TEXT,            -- 项目名称
    assessor TEXT,                -- 评估人
    status TEXT DEFAULT 'draft',  -- draft / done
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- 评估结果明细
CREATE TABLE assessment_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL REFERENCES assessments(id),
    item_id INTEGER NOT NULL REFERENCES checklist_items(id),
    result TEXT DEFAULT 'pending', -- pass / fail / na / pending
    notes TEXT,
    updated_at TEXT DEFAULT (datetime('now'))
);
```

## 4. API 设计

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/chips | 芯片列表 |
| GET | /api/chips/{id} | 芯片详情 + 检查项（按分类、模块分组） |
| PUT | /api/chips/{id} | 更新芯片信息（管理端） |
| POST | /api/items | 新增检查项 |
| PUT | /api/items/{id} | 编辑检查项 |
| DELETE | /api/items/{id} | 删除检查项 |
| POST | /api/items/batch | 批量排序 |
| POST | /api/assessments | 创建评估 |
| GET | /api/assessments/{id} | 获取评估详情 |
| PUT | /api/assessments/{id}/results | 保存评估结果（批量） |
| GET | /api/assessments/{id}/report | 获取评估报告数据 |
| POST | /api/import | 从 Excel 批量导入（管理端） |

## 5. 页面设计

### 5.1 首页 `/`
- 芯片卡片列表，显示名称、版本、检查项数量
- 搜索/筛选
- 点击进入审查清单页

### 5.2 审查清单页 `/chip/{id}`
- Tab 切换：硬件审查 / 应用审查
- 左侧模块筛选（供电电源 / GPIO / ADC...）
- 上方：搜索框、优先级筛选（必须/推荐）
- 表格展示：编号、审查项、所属模块、优先级、详细说明、PIN脚说明、参考资料
  - 详细说明中嵌入图片（如果有）
- "开始评估"按钮 → 进入评估模式

### 5.3 评估页 `/chip/{id}/assess`
- 表单填写：客户名称、项目名称、评估人
- 逐模块、逐项展示检查项
- 每项三个按钮：通过 / 不通过 / 不适用
- 可备注
- 进度条显示完成率
- "导出报告"按钮 → 生成 PDF 下载 + 保存评估记录

### 5.4 报告预览 `/assessment/{id}/report`
- 统计摘要：总数/通过/不通过/不适用/未评估，通过率
- 不通过项清单（高亮）
- 各模块统计
- 导出 PDF / 打印

### 5.5 管理后台 `/admin`
- 简单密码登录
- 芯片管理：新增芯片、导入 Excel
- 检查项编辑：表格内联编辑、拖拽排序、上传图片
- 修订记录管理

## 6. 图片处理

- Excel 中图片已提取到 `images/{芯片型号}/` 目录
- 导入时：图片文件名关联到具体检查项
- 前端：图片路径存入数据库，前端通过 API 或静态资源加载
- 管理端：支持上传新图片替换

## 7. 报告导出

前端使用 jsPDF 生成 PDF，包含：
- 封面：芯片名称、客户名称、项目名称、评估人、日期
- 统计概览表
- 不通过项详情（表格，含模块、检查项、说明、备注）
- 全部审查结果明细表

## 8. 数据导入

提供一次性脚本 `import_excel_to_db.py`：
- 解析 `checklist_md/` 下的 Markdown 和对应 `images/` 目录
- 写入 SQLite 数据库

## 9. 扩展能力

系统设计时考虑了后续扩展，三种场景都支持：

### 9.1 新增芯片（最常见）
- 管理后台直接新增芯片，手动添加检查项
- 或者用 Excel 导入：新芯片的 Excel → 自动解析 4 个 Sheet → 写入数据库
- 图片自动提取关联

### 9.2 新增审查分类（如"生产审查清单"）
- `checklist_categories` 表支持动态添加分类
- 管理后台可新建分类、定义列结构
- 每个分类可以有不同的列配置（如硬件有 PIN脚说明，应用审查没有）

### 9.3 新增列/字段（如加一列"测试方法"）
- 在 `checklist_items` 表中增加 `extra_fields TEXT` 字段（JSON 格式）
- 管理后台配置自定义列，存储在分类表的 `custom_columns` 字段
- 前端表格根据分类配置动态渲染列，无需改代码

示例 —— `checklist_categories` 增加配置字段：

```sql
ALTER TABLE checklist_categories ADD COLUMN custom_columns TEXT;
-- JSON: [{"key":"test_method","label":"测试方法","type":"text"}]
```

这样后续加列、加分类、加芯片都不需要动数据库结构，管理后台配置即可。

## 10. 目录结构

```
Checklist_Web/
├── plan/                    # 设计文档
├── checklist_excel/         # 原始 Excel
├── checklist_md/            # 转换后的 Markdown + 图片
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── models.py            # 数据库模型
│   ├── routes/              # API 路由
│   ├── import_excel_to_db.py
│   └── checklist.db         # SQLite 数据库
└── frontend/
    ├── src/
    │   ├── pages/           # 各页面组件
    │   ├── components/      # 通用组件
    │   └── api/             # API 请求封装
    └── package.json
```

## 11. 实施步骤

| 阶段 | 内容 | 预估 |
|------|------|------|
| 1 | 后端搭建：FastAPI + SQLite 模型 + API | 先做 |
| 2 | 数据导入：从 Markdown 导入数据到数据库 | 先做 |
| 3 | 前端首页 + 审查清单查看页 | 核心 |
| 4 | 评估模式 + 报告导出 | 核心 |
| 5 | 管理后台 | 核心 |
| 6 | 未来：AI 对话框集成 | 后续 |

## 12. 待确认事项

1. 管理后台是否需要登录？简单密码即可，还是不需要？
2. 评估数据是否需要持久化保存？还是用完即删、只出报告？
3. 部署环境？内网服务器还是公网？
4. 前端框架 OK 吗？React + Ant Design，还是团队更熟悉 Vue？
