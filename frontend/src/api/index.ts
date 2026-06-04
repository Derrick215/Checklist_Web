export interface Chip {
  id: number;
  name: string;
  full_name: string;
  version: string;
  publish_date: string;
  category_count: number;
  item_count: number;
}

export interface ChecklistItem {
  id: number;
  code: string;
  item_name: string;
  module: string;
  priority: string;
  item_type: string;
  version: string;
  detail_desc: string;
  pin_desc: string;
  reference_doc: string;
  item_date: string;
  images: string[];
  extra_fields: string | null;
  sort_order: number;
  status?: string;
}

export interface ChecklistCategory {
  id: number;
  name: string;
  sort_order: number;
  items: ChecklistItem[];
}

export interface Revision {
  id: number;
  version: string;
  rev_date: string;
  changes: string;
}

export interface ChipChecklist {
  id: number;
  name: string;
  full_name: string;
  version: string;
  publish_date: string;
  declaration: string;
  categories: ChecklistCategory[];
  revisions: Revision[];
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error((body as Record<string, unknown>).detail as string || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function getChips(): Promise<Chip[]> {
  return request<Chip[]>("/api/chips");
}

export async function getChipChecklist(id: number, preview = false, search = "", priority = ""): Promise<ChipChecklist> {
  const params = new URLSearchParams({ preview: String(preview) });
  if (search) params.set("search", search);
  if (priority) params.set("priority", priority);
  return request<ChipChecklist>(`/api/chips/${id}/checklist?${params}`);
}

export async function createItem(data: Record<string, unknown>) {
  return request<{ id: number }>("/api/items", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function updateItem(id: number, data: Record<string, unknown>) {
  return request<{ id: number }>(`/api/items/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function deleteItem(id: number) {
  await fetch(`/api/items/${id}`, { method: "DELETE" });
}

export async function batchSort(items: { id: number; sort_order: number }[]) {
  await fetch(`/api/items/batch-sort`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items }),
  });
}

export async function createChip(data: Record<string, unknown>) {
  return request<{ id: number; name: string }>("/api/chips", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function updateChip(id: number, data: Record<string, unknown>) {
  return request<{ id: number; name: string }>(`/api/chips/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function importExcel() {
  return request<{ ok: boolean }>("/api/import/excel", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
}

export async function uploadImage(chipName: string, file: File): Promise<{ filename: string; url: string }> {
  const formData = new FormData();
  formData.append("file", file);
  return request<{ filename: string; url: string }>(`/api/upload-image/${encodeURIComponent(chipName)}`, {
    method: "POST",
    body: formData,
  });
}

export async function publishChip(chipId: number): Promise<{ published_count: number }> {
  return request<{ published_count: number }>(`/api/chips/${chipId}/publish`, { method: "POST" });
}

export interface AssessmentResult {
  item_id: number;
  result: string;
  notes: string;
}

export interface Assessment {
  id: number;
  chip_id: number;
  customer_name: string;
  project_name: string;
  assessor: string;
  status: string;
  results: AssessmentResult[];
}

export interface AssessmentSummary {
  id: number;
  chip_id: number;
  customer_name: string;
  project_name: string;
  assessor: string;
  status: string;
}

export async function saveAssessment(data: {
  chip_id: number;
  customer_name: string;
  project_name: string;
  assessor: string;
  results: AssessmentResult[];
}): Promise<{ id: number }> {
  return request<{ id: number }>("/api/assessments", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function getAssessment(id: number): Promise<Assessment> {
  return request<Assessment>(`/api/assessments/${id}`);
}

export async function listAssessments(chipId: number): Promise<AssessmentSummary[]> {
  return request<AssessmentSummary[]>(`/api/assessments/by-chip/${chipId}`);
}

export function imageUrl(chip: string, filename: string): string {
  return `/api/images/${chip}/${filename}`;
}
