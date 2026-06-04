import { useEffect, useState } from "react";
import {
  Table, Button, Modal, Input, Space, Tag, Select, message, Spin, Popconfirm, Upload
} from "antd";
import { PlusOutlined, DeleteOutlined, ImportOutlined, UploadOutlined } from "@ant-design/icons";
import {
  getChips, createChip,
  getChipChecklist, createItem, updateItem, deleteItem, batchSort, importExcel,
  uploadImage, publishChip, imageUrl,
} from "../api";
import type { Chip, ChipChecklist, ChecklistItem } from "../api";
import { sanitizeHtml } from "../utils/sanitize";

export default function AdminPage() {
  const [chips, setChips] = useState<Chip[]>([]);
  const [selectedChipId, setSelectedChipId] = useState<number | null>(null);
  const [checklist, setChecklist] = useState<ChipChecklist | null>(null);
  const [loading, setLoading] = useState(false);

  const [newChipModal, setNewChipModal] = useState(false);
  const [newChipName, setNewChipName] = useState("");
  const [newChipVersion, setNewChipVersion] = useState("");

  const [editItemModal, setEditItemModal] = useState(false);
  const [editingItem, setEditingItem] = useState<ChecklistItem | null>(null);
  const [publishing, setPublishing] = useState(false);

  useEffect(() => {
    getChips().then(setChips);
  }, []);

  const loadChecklist = (chipId: number) => {
    setSelectedChipId(chipId);
    setLoading(true);
    getChipChecklist(chipId, true)
      .then(setChecklist)
      .finally(() => setLoading(false));
  };

  const handleCreateChip = async () => {
    if (!newChipName.trim()) return;
    await createChip({ name: newChipName.trim(), version: newChipVersion.trim() || "V1.0" });
    setNewChipModal(false);
    setNewChipName("");
    setNewChipVersion("");
    getChips().then(setChips);
  };

  const handleImport = async () => {
    setLoading(true);
    try {
      await importExcel();
      message.success("导入完成");
      getChips().then(setChips);
      if (selectedChipId) loadChecklist(selectedChipId);
    } catch {
      message.error("导入失败");
    } finally {
      setLoading(false);
    }
  };

  const handleSaveItem = async (values: Record<string, unknown>) => {
    if (editingItem?.id) {
      await updateItem(editingItem.id, values);
      message.success("已保存（草稿）");
    } else {
      await createItem(values);
      message.success("已新增（草稿）");
    }
    setEditItemModal(false);
    if (selectedChipId) loadChecklist(selectedChipId);
  };

  const handlePublishAll = async () => {
    if (!selectedChipId) return;
    setPublishing(true);
    try {
      const res = await publishChip(selectedChipId);
      message.success(`已发布 ${res.published_count} 项变更`);
      loadChecklist(selectedChipId);
    } catch {
      message.error("发布失败");
    } finally {
      setPublishing(false);
    }
  };

  const handleDeleteItem = async (itemId: number) => {
    await deleteItem(itemId);
    message.success("已删除");
    if (selectedChipId) loadChecklist(selectedChipId);
  };

  const handleSortUp = async (item: ChecklistItem, items: ChecklistItem[]) => {
    const idx = items.findIndex((i) => i.id === item.id);
    if (idx <= 0) return;
    const newItems = [...items];
    [newItems[idx - 1], newItems[idx]] = [newItems[idx], newItems[idx - 1]];
    await batchSort(
      newItems.map((it, i) => ({ id: it.id, sort_order: i }))
    );
    if (selectedChipId) loadChecklist(selectedChipId);
  };

  const handleSortDown = async (item: ChecklistItem, items: ChecklistItem[]) => {
    const idx = items.findIndex((i) => i.id === item.id);
    if (idx >= items.length - 1) return;
    const newItems = [...items];
    [newItems[idx], newItems[idx + 1]] = [newItems[idx + 1], newItems[idx]];
    await batchSort(
      newItems.map((it, i) => ({ id: it.id, sort_order: i }))
    );
    if (selectedChipId) loadChecklist(selectedChipId);
  };

  const draftCount = checklist
    ? checklist.categories.reduce((sum, cat) =>
        sum + cat.items.filter((i) => i.status === "draft").length, 0)
    : 0;

  return (
    <div>
      <h2>管理后台</h2>

      <Space style={{ marginBottom: 16 }} wrap>
        <Select
          placeholder="选择芯片"
          value={selectedChipId}
          onChange={(v) => loadChecklist(v)}
          style={{ width: 200 }}
          options={chips.map((c) => ({ value: c.id, label: `${c.name} (${c.version})` }))}
        />
        <Button icon={<PlusOutlined />} onClick={() => setNewChipModal(true)}>
          新增芯片
        </Button>
        <Button icon={<ImportOutlined />} onClick={handleImport}>
          从 Excel 重新导入
        </Button>
        {selectedChipId && checklist && (
          <>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => {
                setEditingItem({
                  id: 0, code: "", item_name: "", module: "", priority: "",
                  item_type: "", version: "", detail_desc: "", pin_desc: "",
                  reference_doc: "", item_date: "", images: [], extra_fields: null, sort_order: 0,
                } as ChecklistItem);
                setEditItemModal(true);
              }}
            >
              新增检查项
            </Button>
            <Button
              type="primary"
              danger
              onClick={handlePublishAll}
              loading={publishing}
            >
              全量发布{draftCount > 0 ? ` (${draftCount} 项待发布)` : ""}
            </Button>
          </>
        )}
      </Space>

      {loading ? (
        <Spin size="large" style={{ display: "block", marginTop: 40 }} />
      ) : checklist ? (
        checklist.categories.map((cat) => (
          <div key={cat.id} style={{ marginBottom: 24 }}>
            <h3>{cat.name} ({cat.items.length} 项)</h3>
            <Table
              dataSource={cat.items.map((item, idx) => ({ ...item, key: item.id, _idx: idx }))}
              columns={[
                { title: "编号", dataIndex: "code", width: 100 },
                { title: "审查项", dataIndex: "item_name", width: 200 },
                { title: "模块", dataIndex: "module", width: 100 },
                {
                  title: "优先级", dataIndex: "priority", width: 80,
                  render: (v: string) => <Tag color={v === "必须" ? "red" : "blue"}>{v}</Tag>,
                },
                { title: "版本", dataIndex: "version", width: 70 },
                {
                  title: "状态", dataIndex: "status", width: 70,
                  render: (v: string) => (
                    <Tag color={v === "draft" ? "orange" : "green"}>
                      {v === "draft" ? "草稿" : "已发布"}
                    </Tag>
                  ),
                },
                {
                  title: "操作", key: "actions", width: 200,
                  render: (_: unknown, record: ChecklistItem & { _idx: number }) => (
                    <Space>
                      <Button
                        size="small"
                        onClick={() => { setEditingItem(record); setEditItemModal(true); }}
                      >
                        编辑
                      </Button>
                      <Button
                        size="small"
                        onClick={() => handleSortUp(record, cat.items)}
                        disabled={record._idx === 0}
                      >
                        上移
                      </Button>
                      <Button
                        size="small"
                        onClick={() => handleSortDown(record, cat.items)}
                        disabled={record._idx >= cat.items.length - 1}
                      >
                        下移
                      </Button>
                      <Popconfirm title="确认删除?" onConfirm={() => handleDeleteItem(record.id)}>
                        <Button size="small" danger icon={<DeleteOutlined />} />
                      </Popconfirm>
                    </Space>
                  ),
                },
              ]}
              size="small"
              pagination={{ pageSize: 50 }}
              scroll={{ x: 900 }}
            />
          </div>
        ))
      ) : (
        <div style={{ color: "#999", marginTop: 40, textAlign: "center" }}>
          选择芯片开始管理
        </div>
      )}

      {/* New Chip Modal */}
      <Modal
        title="新增芯片"
        open={newChipModal}
        onOk={handleCreateChip}
        onCancel={() => setNewChipModal(false)}
      >
        <Space direction="vertical" style={{ width: "100%" }}>
          <div>芯片型号 <Input value={newChipName} onChange={(e) => setNewChipName(e.target.value)} placeholder="如 YTM32B2xxx" /></div>
          <div>版本 <Input value={newChipVersion} onChange={(e) => setNewChipVersion(e.target.value)} placeholder="V1.0" /></div>
        </Space>
      </Modal>

      {/* Edit Item Modal */}
      <Modal
        title={editingItem?.id ? "编辑检查项" : "新增检查项"}
        open={editItemModal}
        onCancel={() => setEditItemModal(false)}
        width={700}
        footer={null}
      >
        {editingItem && (
          <ItemForm
            key={editingItem.id}
            item={editingItem}
            categoryId={checklist?.categories[0]?.id || 0}
            chipName={checklist?.name || ""}
            onSave={handleSaveItem}
            onCancel={() => setEditItemModal(false)}
          />
        )}
      </Modal>
    </div>
  );
}

function ItemForm({
  item, categoryId, chipName, onSave, onCancel
}: {
  item: ChecklistItem;
  categoryId: number;
  chipName: string;
  onSave: (v: Record<string, unknown>) => void;
  onCancel: () => void;
}) {
  const [values, setValues] = useState<Record<string, unknown>>({
    category_id: categoryId,
    code: item.code || "",
    item_name: item.item_name || "",
    module: item.module || "",
    priority: item.priority || "推荐",
    item_type: item.item_type || "硬件",
    version: item.version || "V1.0",
    detail_desc: item.detail_desc || "",
    pin_desc: item.pin_desc || "",
    reference_doc: item.reference_doc || "",
    item_date: item.item_date || "",
    images: item.images || [],
    sort_order: item.sort_order || 0,
  });

  const set = (k: string, v: unknown) => setValues((p) => ({ ...p, [k]: v }));

  const insertImageTag = (url: string) => {
    const imgTag = `<img src="${url}" style="max-width:100%;margin:4px 0"/>`;
    const current = String(values.detail_desc || "");
    set("detail_desc", current + imgTag + "\n");
  };

  const handleImageUpload = async (file: File) => {
    try {
      const result = await uploadImage(chipName, file);
      insertImageTag(result.url);
      message.success("图片已上传");
    } catch {
      message.error("图片上传失败");
    }
  };

  const handlePaste = async (e: React.ClipboardEvent) => {
    const items = e.clipboardData?.items;
    if (!items) return;
    for (let i = 0; i < items.length; i++) {
      if (items[i].type.startsWith("image/")) {
        e.preventDefault();
        const file = items[i].getAsFile();
        if (file) {
          try {
            const result = await uploadImage(chipName, file);
            insertImageTag(result.url);
            message.success("图片已粘贴");
          } catch {
            message.error("图片粘贴失败");
          }
        }
        return;
      }
    }
  };

  const detailHtml = String(values.detail_desc || "");

  return (
    <Space direction="vertical" style={{ width: "100%" }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
        <div>编号 <Input value={String(values.code)} onChange={(e) => set("code", e.target.value)} /></div>
        <div>审查项 <Input value={String(values.item_name)} onChange={(e) => set("item_name", e.target.value)} /></div>
        <div>模块 <Input value={String(values.module)} onChange={(e) => set("module", e.target.value)} /></div>
        <div>
          优先级
          <Select value={String(values.priority)} onChange={(v) => set("priority", v)} style={{ width: "100%" }}
            options={[{ value: "必须", label: "必须" }, { value: "推荐", label: "推荐" }, { value: "高", label: "高" }]} />
        </div>
        <div>
          类型
          <Select value={String(values.item_type)} onChange={(v) => set("item_type", v)} style={{ width: "100%" }}
            options={[{ value: "硬件", label: "硬件" }, { value: "应用审查", label: "应用审查" }]} />
        </div>
        <div>版本 <Input value={String(values.version)} onChange={(e) => set("version", e.target.value)} /></div>
        <div>日期 <Input value={String(values.item_date)} onChange={(e) => set("item_date", e.target.value)} /></div>
        <div>参考资料 <Input value={String(values.reference_doc)} onChange={(e) => set("reference_doc", e.target.value)} /></div>
      </div>
      <div>
        <div style={{ marginTop: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>详细说明</span>
          <Upload
            accept="image/*"
            showUploadList={false}
            beforeUpload={(file) => { handleImageUpload(file); return false; }}
          >
            <Button size="small" icon={<UploadOutlined />}>上传图片</Button>
          </Upload>
        </div>
        <Input.TextArea rows={6} value={detailHtml} onChange={(e) => set("detail_desc", e.target.value)} onPaste={handlePaste} />
        {detailHtml.includes("<img") && (
          <div style={{ marginTop: 4, padding: 8, background: "#fafafa", borderRadius: 4, border: "1px dashed #d9d9d9" }}>
            <div style={{ fontSize: 12, color: "#999", marginBottom: 4 }}>图片预览:</div>
            <div dangerouslySetInnerHTML={{ __html: sanitizeHtml(detailHtml) }} />
          </div>
        )}
      </div>
      <div>
        <div style={{ marginTop: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>关联图片</span>
          <Upload
            accept="image/*"
            showUploadList={false}
            beforeUpload={async (file) => {
              try {
                const result = await uploadImage(chipName, file);
                const newImages = [...(values.images as string[]), result.filename];
                set("images", newImages);
                message.success("图片已添加");
              } catch { message.error("图片添加失败"); }
              return false;
            }}
          >
            <Button size="small" icon={<UploadOutlined />}>添加图片</Button>
          </Upload>
        </div>
        {(values.images as string[]).length > 0 ? (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 4 }}>
            {(values.images as string[]).map((img, i) => (
              <div key={i} style={{ position: "relative", border: "1px solid #d9d9d9", borderRadius: 4, padding: 4 }}>
                <img src={imageUrl(chipName, img)} alt={img} style={{ maxWidth: 120, maxHeight: 80, display: "block" }} />
                <Button
                  size="small" danger type="link"
                  style={{ position: "absolute", top: -8, right: -8, padding: 0, fontSize: 12, lineHeight: 1 }}
                  onClick={() => {
                    const newImages = (values.images as string[]).filter((_, j) => j !== i);
                    set("images", newImages);
                  }}
                >
                  x
                </Button>
                <div style={{ fontSize: 10, color: "#999", textAlign: "center", maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{img}</div>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ color: "#ccc", fontSize: 12, marginTop: 4 }}>暂无图片</div>
        )}
      </div>
      <div>
        <div style={{ marginTop: 8 }}>关联PIN脚说明</div>
        <Input.TextArea rows={2} value={String(values.pin_desc)} onChange={(e) => set("pin_desc", e.target.value)} />
      </div>
      <div style={{ marginTop: 12 }}>
        <Button type="primary" onClick={() => onSave(values)}>保存（草稿）</Button>
        <Button style={{ marginLeft: 8 }} onClick={onCancel}>取消</Button>
      </div>
    </Space>
  );
}
