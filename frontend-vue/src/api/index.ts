// ★ 从 React 项目直接复制，纯 fetch 调用，无框架依赖
export interface ChipCategoryStat {
  name: string;
  count: number;
}

export interface Chip {
  id: number;
  name: string;
  full_name: string;
  version: string;
  publish_date: string;
  category_count: number;
  item_count: number;
  categories: ChipCategoryStat[];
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
  chip_id: number;
  version: string;
  rev_date: string;
  changes: string;
  status?: string;
}

export async function getRevisions(chipId: number): Promise<Revision[]> {
  return request<Revision[]>(`/api/chips/${chipId}/revisions`);
}

export async function createRevision(data: Omit<Revision, 'id'>): Promise<{ id: number }> {
  return request<{ id: number }>(`/api/chips/${data.chip_id}/revisions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function updateRevision(id: number, data: Partial<Omit<Revision, 'id' | 'chip_id'>>): Promise<{ id: number }> {
  return request<{ id: number }>(`/api/chips/revisions/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function deleteRevision(id: number): Promise<void> {
  const res = await fetch(`/api/chips/revisions/${id}`, {
    method: "DELETE",
    headers: { 'Authorization': `Bearer ${getToken()}` },
  });
  if (!res.ok) throw new Error(`删除失败 (${res.status})`);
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

function getToken(): string {
  try {
    return localStorage.getItem('checklist_token') || ''
  } catch { return '' }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    ...(options?.headers as Record<string, string> || {}),
  }
  const token = getToken()
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    // 401 未授权 → 清除 token 并跳转登录页
    if (res.status === 401) {
      localStorage.removeItem('checklist_token')
      window.location.href = '/login'
      throw new Error('登录已过期，请重新登录')
    }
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
  const res = await fetch(`/api/items/${id}`, {
    method: "DELETE",
    headers: { 'Authorization': `Bearer ${getToken()}` },
  });
  if (!res.ok) throw new Error(`删除失败 (${res.status})`);
}

export async function batchSort(items: { id: number; sort_order: number }[]) {
  const res = await fetch(`/api/items/batch-sort`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", 'Authorization': `Bearer ${getToken()}` },
    body: JSON.stringify({ items }),
  });
  if (!res.ok) throw new Error(`排序失败 (${res.status})`);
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

// ==============================
// 认证 API
// ==============================

export interface LoginResponse {
  access_token: string;
  token_type: string;
  username: string;
  role: string;
}

export interface UserInfo {
  id: number;
  username: string;
  role: string;
  created_at: string;
}

export async function loginApi(username: string, password: string): Promise<LoginResponse> {
  return request<LoginResponse>('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
}

export async function getMe(): Promise<UserInfo> {
  return request<UserInfo>('/api/auth/me');
}

export async function registerUser(data: { username: string; password: string; role: string }): Promise<{ id: number }> {
  return request<{ id: number }>('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

export async function listUsers(): Promise<UserInfo[]> {
  return request<UserInfo[]>('/api/auth/users');
}

export async function deleteUserApi(id: number): Promise<void> {
  const res = await fetch(`/api/auth/users/${id}`, {
    method: 'DELETE',
    headers: { 'Authorization': `Bearer ${getToken()}` },
  });
  if (!res.ok) {
    if (res.status === 401) {
      localStorage.removeItem('checklist_token')
      window.location.href = '/login'
    }
    throw new Error(`删除用户失败 (${res.status})`);
  }
}
