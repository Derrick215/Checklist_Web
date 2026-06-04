// ★ 从 React 项目复制，仅改 import 路径（@/api, @/utils）
import jsPDF from "jspdf";
import type { ChipChecklist, ChecklistItem } from "@/api";
import { ensureChineseFont } from "@/utils/chineseFont";

interface AssessState {
  results: Record<number, string>;
  notes: Record<number, string>;
  customer: string;
  project: string;
  assessor: string;
}

export async function generatePdf(
  data: ChipChecklist,
  allItems: ChecklistItem[],
  state: AssessState
) {
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });

  const fontBase64 = await ensureChineseFont();
  if (fontBase64) {
    doc.addFileToVFS("ChineseFont.ttf", fontBase64);
    doc.addFont("ChineseFont.ttf", "ChineseFont", "normal");
    doc.setFont("ChineseFont");
  }

  const pageW = 190;
  let y = 15;

  const addPage = () => {
    doc.addPage();
    y = 15;
  };

  const checkPage = (h: number) => {
    if (y + h > 280) addPage();
  };

  // ---- Cover / Header ----
  doc.setFontSize(18);
  doc.text(`${data.name} 应用审查评估报告`, 10, y);
  y += 12;
  doc.setFontSize(10);
  doc.text(`芯片版本: ${data.version}   发布日期: ${data.publish_date}`, 10, y);
  y += 6;
  doc.text(`客户: ${state.customer || "-"}   项目: ${state.project || "-"}   评估人: ${state.assessor || "-"}`, 10, y);
  y += 6;
  doc.text(`评估日期: ${new Date().toLocaleDateString("zh-CN")}`, 10, y);
  y += 10;

  // ---- Summary ----
  const stats = { pass: 0, fail: 0, na: 0, pending: 0 };
  allItems.forEach((item) => {
    const r = state.results[item.id] || "pending";
    if (r === "pass") stats.pass++;
    else if (r === "fail") stats.fail++;
    else if (r === "na") stats.na++;
    else stats.pending++;
  });

  doc.setFontSize(13);
  doc.text("评估统计", 10, y);
  y += 8;
  doc.setFontSize(10);
  doc.text(
    `总计: ${allItems.length} | 通过: ${stats.pass} | 不通过: ${stats.fail} | 不适用: ${stats.na} | 待评估: ${stats.pending}`,
    10, y
  );
  const passRate = allItems.length > stats.na ? Math.round((stats.pass / (allItems.length - stats.na)) * 100) : 0;
  doc.text(`通过率: ${passRate}% (不含不适用项)`, 10, y + 6);
  y += 14;

  // ---- Fail items ----
  const failItems = allItems.filter((item) => state.results[item.id] === "fail");
  if (failItems.length > 0) {
    checkPage(20);
    doc.setFontSize(12);
    doc.setTextColor(200, 0, 0);
    doc.text(`不通过项 (${failItems.length})`, 10, y);
    y += 8;
    doc.setTextColor(0, 0, 0);
    doc.setFontSize(8);

    failItems.forEach((item) => {
      checkPage(14);
      const note = state.notes[item.id] || "-";
      doc.text(
        `${item.code} ${item.item_name} [${item.module}] - ${note}`,
        12, y, { maxWidth: pageW - 4 }
      );
      y += 5;
    });
    y += 4;
  }

  // ---- Full detail table ----
  checkPage(20);
  addPage();
  doc.setFontSize(12);
  doc.text("审查明细", 10, y);
  y += 8;
  doc.setFontSize(7);

  // Table header
  const cols = [
    { w: 18, label: "编号" },
    { w: 42, label: "审查项" },
    { w: 28, label: "模块" },
    { w: 16, label: "优先" },
    { w: 16, label: "结果" },
    { w: 70, label: "备注" },
  ];

  cols.forEach((c, i) => {
    const x = 10 + cols.slice(0, i).reduce((s, cc) => s + cc.w, 0);
    doc.rect(x, y - 5, c.w, 6);
    doc.text(c.label, x + 1, y - 1);
  });
  y += 4;

  allItems.forEach((item) => {
    checkPage(6);
    const rowY = y;
    const result = state.results[item.id] || "pending";
    const note = state.notes[item.id] || "";
    const resultLabel: Record<string, string> = { pass: "P", fail: "F", na: "N/A", pending: "-" };

    const values = [
      item.code,
      item.item_name.length > 20 ? item.item_name.slice(0, 18) + ".." : item.item_name,
      item.module,
      item.priority,
      resultLabel[result] || "-",
      note.length > 50 ? note.slice(0, 48) + ".." : note,
    ];

    cols.forEach((c, i) => {
      const x = 10 + cols.slice(0, i).reduce((s, cc) => s + cc.w, 0);
      if (result === "fail") doc.setTextColor(200, 0, 0);
      else if (result === "pass") doc.setTextColor(0, 130, 0);
      else doc.setTextColor(0, 0, 0);
      doc.text(values[i] || "", x + 1, rowY);
    });
    doc.setTextColor(0, 0, 0);
    y += 5;
  });

  doc.save(`${data.name}_审查评估报告.pdf`);
}
