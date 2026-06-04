import { useEffect, useState, useReducer, useMemo } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { Table, Button, Tag, Select, Space, Progress, Input, Modal, Spin, message } from "antd";
import { getChipChecklist, getAssessment, saveAssessment } from "../api";
import type { ChipChecklist, ChecklistItem } from "../api";
import { generatePdf } from "../components/PdfReport";

type Result = "pass" | "fail" | "na" | "pending";

interface AssessState {
  results: Record<number, Result>;
  notes: Record<number, string>;
  customer: string;
  project: string;
  assessor: string;
}

type Action =
  | { type: "set_result"; itemId: number; result: Result }
  | { type: "set_note"; itemId: number; note: string }
  | { type: "set_field"; field: string; value: string }
  | { type: "load"; state: AssessState };

function assessReducer(state: AssessState, action: Action): AssessState {
  switch (action.type) {
    case "set_result":
      return { ...state, results: { ...state.results, [action.itemId]: action.result } };
    case "set_note":
      return { ...state, notes: { ...state.notes, [action.itemId]: action.note } };
    case "set_field":
      return { ...state, [action.field]: action.value };
    case "load":
      return action.state;
    default:
      return state;
  }
}

export default function AssessPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const assessmentId = searchParams.get("assessment_id");
  const [data, setData] = useState<ChipChecklist | null>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [saving, setSaving] = useState(false);

  const [state, dispatch] = useReducer(assessReducer, {
    results: {},
    notes: {},
    customer: "",
    project: "",
    assessor: "",
  });

  useEffect(() => {
    if (id) {
      setLoading(true);
      const chipId = Number(id);
      getChipChecklist(chipId).then(setData).finally(() => setLoading(false));

      if (assessmentId) {
        getAssessment(Number(assessmentId))
          .then((a) => {
            const results: Record<number, Result> = {};
            const notes: Record<number, string> = {};
            a.results.forEach((r) => {
              results[r.item_id] = r.result as Result;
              notes[r.item_id] = r.notes;
            });
            dispatch({
              type: "load",
              state: {
                results,
                notes,
                customer: a.customer_name,
                project: a.project_name,
                assessor: a.assessor,
              },
            });
          })
          .catch(() => message.error("加载评估记录失败"));
      }
    }
  }, [id, assessmentId]);

  const allItems = useMemo(() => {
    if (!data) return [];
    return data.categories.flatMap((cat) => cat.items);
  }, [data]);

  const stats = useMemo(() => {
    let pass = 0, fail = 0, na = 0, pending = 0;
    allItems.forEach((item) => {
      const r = state.results[item.id] || "pending";
      if (r === "pass") pass++;
      else if (r === "fail") fail++;
      else if (r === "na") na++;
      else pending++;
    });
    return { pass, fail, na, pending, total: allItems.length };
  }, [allItems, state.results]);

  const progress = stats.total > 0 ? Math.round(((stats.total - stats.pending) / stats.total) * 100) : 0;

  const handleSave = async () => {
    if (!data) return;
    setSaving(true);
    try {
      const results = allItems
        .filter((item) => state.results[item.id] && state.results[item.id] !== "pending")
        .map((item) => ({
          item_id: item.id,
          result: state.results[item.id],
          notes: state.notes[item.id] || "",
        }));
      const res = await saveAssessment({
        chip_id: data.id,
        customer_name: state.customer,
        project_name: state.project,
        assessor: state.assessor,
        results,
      });
      setSearchParams({ assessment_id: String(res.id) });
      message.success("评估已保存");
    } catch {
      message.error("保存失败");
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    if (!data) return;
    setExporting(true);
    try {
      await generatePdf(data, allItems, state);
      Modal.success({ title: "报告已生成", content: "PDF 报告已下载" });
    } catch {
      Modal.error({ title: "导出失败", content: "请重试" });
    } finally {
      setExporting(false);
    }
  };

  const resultOptions = [
    { value: "pending", label: "待评估" },
    { value: "pass", label: "通过" },
    { value: "fail", label: "不通过" },
    { value: "na", label: "不适用" },
  ];

  const columns = [
    { title: "编号", dataIndex: "code", key: "code", width: 100 },
    { title: "审查项", dataIndex: "item_name", key: "item_name", width: 200 },
    { title: "所属模块", dataIndex: "module", key: "module", width: 100 },
    {
      title: "评估结果",
      key: "result",
      width: 120,
      render: (_: unknown, record: ChecklistItem) => (
        <Select
          value={state.results[record.id] || "pending"}
          onChange={(v) => dispatch({ type: "set_result", itemId: record.id, result: v })}
          options={resultOptions}
          style={{ width: 100 }}
        />
      ),
    },
    {
      title: "备注",
      key: "note",
      width: 200,
      render: (_: unknown, record: ChecklistItem) => (
        <Input
          value={state.notes[record.id] || ""}
          onChange={(e) => dispatch({ type: "set_note", itemId: record.id, note: e.target.value })}
          placeholder="备注..."
        />
      ),
    },
  ];

  if (loading) return <Spin size="large" style={{ display: "block", marginTop: 100 }} />;
  if (!data) return <div>未找到数据</div>;

  return (
    <div>
      <h2>{data.name} 审查评估</h2>

      <Space style={{ marginBottom: 16 }} wrap>
        <span>客户名称:</span>
        <Input
          value={state.customer}
          onChange={(e) => dispatch({ type: "set_field", field: "customer", value: e.target.value })}
          placeholder="客户名称"
          style={{ width: 200 }}
        />
        <span>项目名称:</span>
        <Input
          value={state.project}
          onChange={(e) => dispatch({ type: "set_field", field: "project", value: e.target.value })}
          placeholder="项目名称"
          style={{ width: 200 }}
        />
        <span>评估人:</span>
        <Input
          value={state.assessor}
          onChange={(e) => dispatch({ type: "set_field", field: "assessor", value: e.target.value })}
          placeholder="评估人"
          style={{ width: 150 }}
        />
      </Space>

      <div style={{ marginBottom: 16, padding: 12, background: "#f5f5f5", borderRadius: 8 }}>
        <Progress percent={progress} style={{ marginBottom: 8 }} />
        <Space>
          <Tag color="green">通过: {stats.pass}</Tag>
          <Tag color="red">不通过: {stats.fail}</Tag>
          <Tag color="orange">不适用: {stats.na}</Tag>
          <Tag>待评估: {stats.pending}</Tag>
        </Space>
        <Space style={{ float: "right" }}>
          <Button type="primary" onClick={handleSave} loading={saving}>
            保存评估
          </Button>
          <Button type="primary" onClick={handleExport} loading={exporting} size="large">
            导出 PDF 报告
          </Button>
        </Space>
      </div>

      <Table
        dataSource={allItems.map((item) => ({ ...item, key: item.id }))}
        columns={columns}
        pagination={{ pageSize: 50, showTotal: (t) => `共 ${t} 项` }}
        scroll={{ x: 800 }}
        size="small"
      />
    </div>
  );
}
