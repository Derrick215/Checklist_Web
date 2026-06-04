import { useEffect, useState, useMemo } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Table, Tabs, Input, Select, Tag, Spin, Button, Space } from "antd";
import { SearchOutlined } from "@ant-design/icons";
import { getChipChecklist, imageUrl } from "../api";
import type { ChipChecklist, ChecklistItem } from "../api";
import { sanitizeHtml } from "../utils/sanitize";
import { useDebounce } from "../hooks/useDebounce";

const priorityColors: Record<string, string> = {
  必须: "red", 推荐: "blue", 高: "orange",
};

export default function ChecklistPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<ChipChecklist | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [priorityFilter, setPriorityFilter] = useState<string>("全部");
  const debouncedSearch = useDebounce(search, 300);

  const priorityParam = priorityFilter === "全部" ? "" : priorityFilter;

  useEffect(() => {
    if (id) {
      setLoading(true);
      getChipChecklist(Number(id), false, debouncedSearch, priorityParam)
        .then(setData)
        .finally(() => setLoading(false));
    }
  }, [id, debouncedSearch, priorityParam]);

  const columns = [
    { title: "编号", dataIndex: "code", key: "code", width: 100 },
    { title: "审查项", dataIndex: "item_name", key: "item_name", width: 220 },
    { title: "所属模块", dataIndex: "module", key: "module", width: 100 },
    {
      title: "优先级",
      dataIndex: "priority",
      key: "priority",
      width: 80,
      render: (v: string) => <Tag color={priorityColors[v] || "default"}>{v}</Tag>,
    },
    { title: "版本", dataIndex: "version", key: "version", width: 70 },
    {
      title: "详细说明",
      dataIndex: "detail_desc",
      key: "detail_desc",
      render: (_: string, record: ChecklistItem) => (
        <div>
          <div dangerouslySetInnerHTML={{ __html: sanitizeHtml((record.detail_desc || "").replace(/\n/g, "<br>")) }} />
          {record.images && record.images.length > 0 && (
            <div style={{ marginTop: 8 }}>
              {record.images.map((img, i) => (
                <img
                  key={i}
                  src={imageUrl(data?.name || "", img)}
                  alt={img}
                  style={{ maxWidth: 300, marginRight: 8, marginBottom: 8, border: "1px solid #eee", borderRadius: 4 }}
                />
              ))}
            </div>
          )}
        </div>
      ),
    },
    ...(data && data.categories.some((c) => c.items.some((i) => i.pin_desc))
      ? [{ title: "关联PIN脚说明", dataIndex: "pin_desc", key: "pin_desc", width: 150 }]
      : []),
    { title: "参考资料", dataIndex: "reference_doc", key: "reference_doc", width: 150 },
  ];

  const tabItems = useMemo(() => {
    if (!data) return [];
    return data.categories.map((cat) => ({
      key: String(cat.id),
      label: `${cat.name} (${cat.items.length})`,
      children: (
        <div>
          <Space style={{ marginBottom: 16 }}>
            <Input
              placeholder="搜索检查项..."
              prefix={<SearchOutlined />}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ width: 300 }}
              allowClear
            />
            <Select
              value={priorityFilter}
              onChange={setPriorityFilter}
              style={{ width: 120 }}
              options={[
                { value: "全部", label: "全部优先级" },
                { value: "必须", label: "必须" },
                { value: "推荐", label: "推荐" },
                { value: "高", label: "高" },
              ]}
            />
            <Button type="primary" onClick={() => navigate(`/chip/${id}/assess`)}>
              开始评估
            </Button>
          </Space>
          <Table
            dataSource={cat.items.map((item) => ({ ...item, key: item.id }))}
            columns={columns}
            pagination={{ pageSize: 50, showTotal: (t) => `共 ${t} 项` }}
            scroll={{ x: 1000 }}
            size="small"
          />
        </div>
      ),
    }));
  }, [data, id]);

  if (loading) return <Spin size="large" style={{ display: "block", marginTop: 100 }} />;
  if (!data) return <div>未找到数据</div>;

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>{data.name} 应用审查清单</h2>
        <Tag color="blue" style={{ marginTop: 4 }}>{data.version}</Tag>
        {data.publish_date && <span style={{ color: "#999", fontSize: 13 }}>发布日期: {data.publish_date}</span>}
      </div>
      <Tabs items={tabItems} />
    </div>
  );
}
