import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, Input, Row, Col, Tag, Spin } from "antd";
import { SearchOutlined } from "@ant-design/icons";
import { getChips } from "../api";
import type { Chip } from "../api";
import { useDebounce } from "../hooks/useDebounce";

export default function HomePage() {
  const [chips, setChips] = useState<Chip[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const debouncedSearch = useDebounce(search, 300);
  const navigate = useNavigate();

  useEffect(() => {
    getChips()
      .then(setChips)
      .finally(() => setLoading(false));
  }, []);

  const filtered = chips.filter(
    (c) =>
      c.name.toLowerCase().includes(debouncedSearch.toLowerCase()) ||
      (c.full_name || "").toLowerCase().includes(debouncedSearch.toLowerCase())
  );

  if (loading) return <Spin size="large" style={{ display: "block", marginTop: 100 }} />;

  return (
    <div>
      <h1 style={{ marginBottom: 24 }}>芯片应用审查清单</h1>
      <Input
        placeholder="搜索芯片型号..."
        prefix={<SearchOutlined />}
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={{ marginBottom: 24, maxWidth: 400 }}
        allowClear
      />
      <Row gutter={[16, 16]}>
        {filtered.map((chip) => (
          <Col key={chip.id} xs={24} sm={12} md={8} lg={6}>
            <Card
              hoverable
              onClick={() => navigate(`/chip/${chip.id}`)}
              style={{ cursor: "pointer" }}
            >
              <h3 style={{ marginBottom: 8 }}>{chip.name}</h3>
              <Tag color="blue">{chip.version}</Tag>
              <Tag>硬件: {Math.ceil(chip.item_count / 2)} 项</Tag>
              <Tag>应用: {Math.floor(chip.item_count / 2)} 项</Tag>
              {chip.publish_date && (
                <div style={{ marginTop: 8, color: "#999", fontSize: 12 }}>
                  发布日期: {chip.publish_date}
                </div>
              )}
            </Card>
          </Col>
        ))}
      </Row>
      {filtered.length === 0 && (
        <div style={{ textAlign: "center", color: "#999", marginTop: 60 }}>未找到匹配的芯片</div>
      )}
    </div>
  );
}
