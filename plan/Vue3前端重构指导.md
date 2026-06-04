# Vue 3 前端重构指导

> 本文档对照现有 React 18 + Ant Design 前端，给出 Vue 3 的等价实现方案，包含完整代码示例。

---

## 一、技术栈对应

| 层 | 当前（React） | Vue 3 等价 |
|---|---|---|
| 框架 | React 19 | Vue 3.5+ (Composition API + `<script setup>`) |
| 语言 | TypeScript 6.0 | TypeScript 5.x (Vue 3 兼容) |
| 构建工具 | Vite 8 | Vite 6+（`create-vue` 脚手架） |
| UI 组件库 | Ant Design 6.4 | Ant Design Vue 4.x |
| 图标 | @ant-design/icons 6 | @ant-design/icons-vue 7 |
| 路由 | react-router-dom 7 | vue-router 4 |
| PDF 导出 | jsPDF 4 | jsPDF 4（纯 JS，直接复用） |
| XSS 防护 | DOMPurify 3 | DOMPurify 3（纯 JS，直接复用） |
| HTTP 请求 | fetch | fetch（或 axios） |

---

## 二、项目初始化

```bash
# 使用 create-vue 脚手架
npm create vue@latest frontend-vue

# 选择以下选项：
# ✔ TypeScript …… Yes
# ✔ JSX Support …… No
# ✔ Vue Router …… Yes
# ✔ Pinia …… Yes
# ✔ Vitest …… No (按需)
# ✔ ESLint …… Yes
# ✔ Prettier …… Yes

# 进入目录安装依赖
cd frontend-vue
npm install ant-design-vue @ant-design/icons-vue jspdf dompurify
npm install -D @types/dompurify
```

---

## 三、目录结构对照

```
当前 React 结构                    Vue 3 等价结构
─────────────                     ────────────
src/
  main.tsx          →             src/main.ts
  App.tsx           →             src/App.vue
  index.css         →             src/assets/main.css
  api/index.ts      →             src/api/index.ts     (几乎不变)
  hooks/useDebounce.ts →          src/composables/useDebounce.ts
  utils/sanitize.ts →             src/utils/sanitize.ts (纯函数，直接复用)
  pages/
    HomePage.tsx    →             src/views/HomeView.vue
    ChecklistPage.tsx →           src/views/ChecklistView.vue
    AssessPage.tsx  →             src/views/AssessView.vue
    AdminPage.tsx   →             src/views/AdminView.vue
  components/
    PdfReport.ts    →             src/utils/pdfReport.ts (纯函数，复用的)
    chineseFont.ts  →             src/utils/chineseFont.ts (纯函数，复用的)
```

---

## 四、入口文件 & 路由

### 4.1 `src/main.ts`

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import Antd from 'ant-design-vue'
import 'ant-design-vue/dist/reset.css'
import App from './App.vue'
import router from './router'
import './assets/main.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(Antd)
app.mount('#app')
```

### 4.2 `src/router/index.ts`

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/',             name: 'home',       component: () => import('@/views/HomeView.vue') },
    { path: '/chip/:id',     name: 'checklist',  component: () => import('@/views/ChecklistView.vue') },
    { path: '/chip/:id/assess', name: 'assess',  component: () => import('@/views/AssessView.vue') },
    { path: '/admin',        name: 'admin',      component: () => import('@/views/AdminView.vue') },
  ],
})

export default router
```

### 4.3 `App.vue`（等价于 React `App.tsx`）

```vue
<script setup lang="ts">
import { useRoute } from 'vue-router'
import { computed } from 'vue'

const route = useRoute()
const selectedKey = computed(() => route.path === '/admin' ? ['admin'] : ['home'])

const menuItems = [
  { key: 'home',  icon: () => null, label: '首页' },
  { key: 'admin', icon: () => null, label: '管理' },
]
</script>

<template>
  <a-layout style="min-height: 100vh">
    <a-layout-header style="display: flex; align-items: center">
      <div style="color: #fff; font-size: 18px; font-weight: 600; margin-right: 40px">
        云途半导体 · 应用审查清单
      </div>
      <a-menu
        theme="dark"
        mode="horizontal"
        :selected-keys="selectedKey"
        :items="menuItems"
        style="flex: 1"
      />
    </a-layout-header>
    <a-layout-content style="padding: 24px; max-width: 1400px; margin: 0 auto; width: 100%">
      <router-view />
    </a-layout-content>
  </a-layout>
</template>
```

> **关键差异：** Vue 用 `<router-view>` 替代 React 的 `<Routes><Route>`。Ant Design Vue 的 `<a-menu>` 自带 `<router-link>` 支持，通常把 `key` 映射到 `path`。

---

## 五、API 层（几乎不改）

现有的 `api/index.ts` 中**所有纯函数都可以直接复用**，因为 `fetch`、`URLSearchParams`、`FormData` 都是浏览器标准 API。

唯一区别：Vue 中没有 React Hooks，API 调用方式略有不同（见下文各页面）。

```typescript
// src/api/index.ts  —— 从 React 版完全照搬
export interface Chip { /* 不变 */ }
export interface ChecklistItem { /* 不变 */ }
export interface ChecklistCategory { /* 不变 */ }
// ... 所有 interface 不变

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options)
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error((body as any).detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export function getChips()              { return request<Chip[]>('/api/chips') }
export function getChipChecklist(...)   { /* 不变 */ }
export function createItem(...)         { /* 不变 */ }
export function imageUrl(chip, filename){ return `/api/images/${chip}/${filename}` }
// ... 所有函数不变
```

---

## 六、页面对照实现

### 6.1 首页 `HomeView.vue` ← `HomePage.tsx`

**React 原始逻辑：**
> `useState` 存储 chips 列表，`useEffect(fn, [])` 在挂载时调用 `getChips()`，`useDebounce` 延迟搜索，`filter` 客户端搜索，`Card` 网格展示，点击 `navigate(/chip/${id})`。

**Vue 3 改写：**

```vue
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { SearchOutlined } from '@ant-design/icons-vue'
import { getChips, type Chip } from '@/api'
import { useDebounce } from '@/composables/useDebounce'

const router = useRouter()
const chips = ref<Chip[]>([])
const loading = ref(true)
const search = ref('')
const debouncedSearch = useDebounce(search, 300)

onMounted(async () => {
  try {
    chips.value = await getChips()
  } finally {
    loading.value = false
  }
})

const filtered = computed(() =>
  chips.value.filter(c =>
    c.name.toLowerCase().includes(debouncedSearch.value.toLowerCase()) ||
    (c.full_name || '').toLowerCase().includes(debouncedSearch.value.toLowerCase())
  )
)

function goToChecklist(chip: Chip) {
  router.push({ name: 'checklist', params: { id: chip.id } })
}
</script>

<template>
  <a-spin v-if="loading" size="large" style="display: block; margin-top: 100px" />

  <template v-else>
    <h1 style="margin-bottom: 24px">芯片应用审查清单</h1>

    <a-input
      v-model:value="search"
      placeholder="搜索芯片型号..."
      style="margin-bottom: 24px; max-width: 400px"
      allow-clear
    >
      <template #prefix><SearchOutlined /></template>
    </a-input>

    <a-row :gutter="[16, 16]">
      <a-col v-for="chip in filtered" :key="chip.id" :xs="24" :sm="12" :md="8" :lg="6">
        <a-card hoverable @click="goToChecklist(chip)" style="cursor: pointer">
          <h3 style="margin-bottom: 8px">{{ chip.name }}</h3>
          <a-tag color="blue">{{ chip.version }}</a-tag>
          <a-tag>硬件: {{ Math.ceil(chip.item_count / 2) }} 项</a-tag>
          <a-tag>应用: {{ Math.floor(chip.item_count / 2) }} 项</a-tag>
          <div v-if="chip.publish_date" style="margin-top: 8px; color: #999; font-size: 12px">
            发布日期: {{ chip.publish_date }}
          </div>
        </a-card>
      </a-col>
    </a-row>

    <div v-if="filtered.length === 0" style="text-align: center; color: #999; margin-top: 60px">
      未找到匹配的芯片
    </div>
  </template>
</template>
```

**对应表：**

| React | Vue 3 |
|-------|-------|
| `useState(init)` | `ref(init)` |
| `useEffect(fn, [])` | `onMounted(fn)` |
| `useMemo(fn, deps)` | `computed(fn)` |
| `useNavigate()` `navigate(url)` | `useRouter()` `router.push(...)` |
| `{chips.map(c => <Card>)}` | `v-for="chip in chips"` |
| `{loading ? <Spin> : <Cards>}` | `v-if="loading"` / `v-else` |
| `onClick={fn}` | `@click="fn"` |
| `dangerouslySetInnerHTML` | `v-html`（同理需 sanitize） |

---

### 6.2 清单页 `ChecklistView.vue` ← `ChecklistPage.tsx`

**核心功能：**
1. 从 URL `params.id` 获取芯片 ID
2. `onMounted` + `watch(debouncedSearch, priorityFilter)` 触发 API 请求
3. Tabs 切换分类（硬件/应用）
4. 分类下 Table 展示，支持搜索框 + 优先级筛选
5. 表格列：编号、审查项、模块、优先级（彩色 Tag）、版本、详细说明（sanitized HTML + 图片）、PIN 脚说明（条件显示）、参考资料
6. "开始评估"按钮跳转评估页

```vue
<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { SearchOutlined } from '@ant-design/icons-vue'
import { getChipChecklist, imageUrl, type ChipChecklist, type ChecklistItem } from '@/api'
import { sanitizeHtml } from '@/utils/sanitize'
import { useDebounce } from '@/composables/useDebounce'

const route = useRoute()
const router = useRouter()
const data = ref<ChipChecklist | null>(null)
const loading = ref(true)
const search = ref('')
const priorityFilter = ref('全部')
const debouncedSearch = useDebounce(search, 300)

const priorityParam = computed(() => priorityFilter.value === '全部' ? '' : priorityFilter.value)

async function fetchChecklist() {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    data.value = await getChipChecklist(id, false, debouncedSearch.value, priorityParam.value)
  } finally {
    loading.value = false
  }
}

onMounted(fetchChecklist)
watch([debouncedSearch, priorityParam], fetchChecklist)

const priorityColors: Record<string, string> = {
  '必须': 'red', '推荐': 'blue', '高': 'orange',
}

const columns = computed(() => {
  const baseCols = [
    { title: '编号',    dataIndex: 'code',         key: 'code',         width: 100 },
    { title: '审查项',  dataIndex: 'item_name',    key: 'item_name',    width: 220 },
    { title: '所属模块', dataIndex: 'module',       key: 'module',       width: 100 },
    { title: '优先级',  dataIndex: 'priority',     key: 'priority',     width: 80 },
    { title: '版本',    dataIndex: 'version',      key: 'version',      width: 70 },
    { title: '详细说明', dataIndex: 'detail_desc',  key: 'detail_desc' },
    { title: '参考资料', dataIndex: 'reference_doc', key: 'reference_doc', width: 150 },
  ]
  // 条件列：只有存在 pin_desc 数据时才显示
  if (data.value?.categories.some(c => c.items.some(i => i.pin_desc))) {
    baseCols.splice(6, 0, { title: '关联PIN脚说明', dataIndex: 'pin_desc', key: 'pin_desc', width: 150 })
  }
  return baseCols
})

const tabItems = computed(() =>
  data.value?.categories.map(cat => ({
    key: String(cat.id),
    label: `${cat.name} (${cat.items.length})`,
  })) ?? []
)

function goAssess() {
  router.push({ name: 'assess', params: { id: route.params.id } })
}
</script>

<template>
  <a-spin v-if="loading" size="large" style="display: block; margin-top: 100px" />
  <div v-else-if="!data">未找到数据</div>

  <template v-else>
    <div style="margin-bottom: 16px">
      <h2 style="margin: 0">{{ data.name }} 应用审查清单</h2>
      <a-tag color="blue" style="margin-top: 4px">{{ data.version }}</a-tag>
      <span v-if="data.publish_date" style="color: #999; font-size: 13px">
        发布日期: {{ data.publish_date }}
      </span>
    </div>

    <a-tabs :items="tabItems">
      <template #tabBarExtraContent>
        <a-space style="margin-bottom: 16px">
          <a-input
            v-model:value="search"
            placeholder="搜索检查项..."
            style="width: 300px"
            allow-clear
          >
            <template #prefix><SearchOutlined /></template>
          </a-input>
          <a-select v-model:value="priorityFilter" style="width: 120px"
            :options="[
              { value: '全部', label: '全部优先级' },
              { value: '必须', label: '必须' },
              { value: '推荐', label: '推荐' },
              { value: '高', label: '高' },
            ]"
          />
          <a-button type="primary" @click="goAssess">开始评估</a-button>
        </a-space>
      </template>

      <template v-for="cat in data.categories" :key="cat.id">
        <a-tab-pane :tab="`${cat.name} (${cat.items.length})`" :key="String(cat.id)">
          <a-table
            :data-source="cat.items"
            :columns="columns"
            :pagination="{ pageSize: 50, showTotal: (total: number) => `共 ${total} 项` }"
            :scroll="{ x: 1000 }"
            size="small"
            :row-key="(r: ChecklistItem) => r.id"
          >
            <!-- 优先级列：彩色 Tag -->
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'priority'">
                <a-tag :color="priorityColors[record.priority] || 'default'">
                  {{ record.priority }}
                </a-tag>
              </template>

              <!-- 详细说明列：sanitized HTML + 图片 -->
              <template v-else-if="column.key === 'detail_desc'">
                <div>
                  <div v-html="sanitizeHtml((record.detail_desc || '').replace(/\n/g, '<br>'))" />
                  <div v-if="record.images?.length" style="margin-top: 8px">
                    <img
                      v-for="(img, i) in record.images"
                      :key="i"
                      :src="imageUrl(data!.name, img)"
                      :alt="img"
                      style="max-width: 300px; margin-right: 8px; margin-bottom: 8px;
                             border: 1px solid #eee; border-radius: 4px"
                    />
                  </div>
                </div>
              </template>
            </template>
          </a-table>
        </a-tab-pane>
      </template>
    </a-tabs>
  </template>
</template>
```

**关键注意点：**

| 事项 | React 写法 | Vue 3 写法 |
|------|-----------|-----------|
| 自定义列渲染 | `columns[i].render(text, record)` | Ant Design Vue 用 `<template #bodyCell="{ column, record }">` + `column.key === 'xxx'` 判断 |
| 条件列 | `... (cond ? [{...}] : [])` | `computed` 中动态 push |
| Tab 切换 | `items` 属性（自带 children） | `items` 属性 + 默认插槽模板循环 `<a-tab-pane>` |
| URL 参数 | `useParams<{id}>()` | `route.params.id`（自动响应式） |

---

### 6.3 评估页 `AssessView.vue` ← `AssessPage.tsx`

**核心功能：**
1. 加载芯片清单 + 可选加载已保存评估
2. 顶部表单：客户名称、项目名称、评估人
3. 所有项目平铺在一个 Table 中，每行可选择：待评估/通过/不通过/不适用 + 备注
4. 进度条统计（通过/不通过/不适用/待评估 数量 + 百分比）
5. 保存评估（POST `/api/assessments`）
6. 导出 PDF（调用 jsPDF 纯函数）

**状态管理：** React 用 `useReducer`，Vue 3 用 `reactive`：

```vue
<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { message, Modal } from 'ant-design-vue'
import {
  getChipChecklist, saveAssessment, getAssessment,
  type ChecklistItem, type ChipChecklist
} from '@/api'
import { generatePdf } from '@/utils/pdfReport'

const route = useRoute()
const chipId = computed(() => Number(route.params.id))

// ---- 状态 ----
const allItems = ref<(ChecklistItem & { disabled?: boolean })[]>([])
const loading = ref(true)
const chipInfo = ref<ChipChecklist | null>(null)

// 等价于 React 的 useReducer
const state = reactive({
  customer: '',
  project: '',
  assessor: '',
  results: {} as Record<number, string>,    // itemId → 'pass'|'fail'|'na'|'pending'
  notes: {} as Record<number, string>,       // itemId → string
})

// ---- 计算属性 ----
const stats = computed(() => {
  const counts = { pass: 0, fail: 0, na: 0, pending: 0 }
  const total = allItems.value.length
  allItems.value.forEach(item => {
    const r = state.results[item.id] || 'pending'
    counts[r as keyof typeof counts]++
  })
  return { ...counts, total, percent: total ? Math.round((counts.pass + counts.fail + counts.na) / total * 100) : 0 }
})

// ---- 初始化 ----
onMounted(async () => {
  try {
    chipInfo.value = await getChipChecklist(chipId.value)
    allItems.value = chipInfo.value.categories.flatMap(c => c.items)

    // 如果 URL 有 assessment_id，加载已保存的评估
    const assessmentId = route.query.assessment_id
    if (assessmentId) {
      const assessment = await getAssessment(Number(assessmentId))
      state.customer = assessment.customer_name
      state.project = assessment.project_name
      state.assessor = assessment.assessor
      assessment.results.forEach(r => {
        state.results[r.item_id] = r.result
        state.notes[r.item_id] = r.notes
      })
    }
  } finally {
    loading.value = false
  }
})

// ---- 保存 ----
async function handleSave() {
  try {
    const results = Object.entries(state.results)
      .filter(([, result]) => result && result !== 'pending')
      .map(([itemId, result]) => ({
        item_id: Number(itemId),
        result,
        notes: state.notes[Number(itemId)] || '',
      }))

    const res = await saveAssessment({
      chip_id: chipId.value,
      customer_name: state.customer,
      project_name: state.project,
      assessor: state.assessor,
      results,
    })
    message.success('评估已保存')
    router.replace({ query: { assessment_id: res.id } })
  } catch (e: any) {
    message.error(e.message || '保存失败')
  }
}

// ---- 导出 PDF ----
async function handleExport() {
  try {
    await generatePdf(chipInfo.value!, allItems.value, state)
    message.success('PDF 已导出')
  } catch (e: any) {
    Modal.error({ title: '导出失败', content: e.message })
  }
}

// ---- 表格列 ----
const columns = [
  { title: '编号',     dataIndex: 'code',       key: 'code',       width: 100 },
  { title: '审查项',   dataIndex: 'item_name',  key: 'item_name',  width: 220 },
  { title: '所属模块', dataIndex: 'module',     key: 'module',     width: 100 },
  { title: '评估结果', key: 'result',           width: 120 },
  { title: '备注',     key: 'note',                                width: 200 },
]

const resultOptions = [
  { value: 'pending', label: '待评估' },
  { value: 'pass',    label: '通过' },
  { value: 'fail',    label: '不通过' },
  { value: 'na',      label: '不适用' },
]

const resultColors: Record<string, string> = {
  pass: 'green', fail: 'red', na: 'default', pending: 'default',
}
</script>

<template>
  <a-spin v-if="loading" size="large" style="display: block; margin-top: 100px" />
  <div v-else-if="!chipInfo">未找到数据</div>

  <template v-else>
    <h2>{{ chipInfo.name }} - 应用审查评估</h2>

    <!-- 评估信息表单 -->
    <a-row :gutter="16" style="margin-bottom: 16px">
      <a-col :span="8">
        <span>客户名称：</span>
        <a-input v-model:value="state.customer" placeholder="输入客户名称" />
      </a-col>
      <a-col :span="8">
        <span>项目名称：</span>
        <a-input v-model:value="state.project" placeholder="输入项目名称" />
      </a-col>
      <a-col :span="8">
        <span>评估人：</span>
        <a-input v-model:value="state.assessor" placeholder="输入评估人" />
      </a-col>
    </a-row>

    <!-- 进度统计 -->
    <a-progress :percent="stats.percent" style="margin-bottom: 12px" />
    <a-space style="margin-bottom: 16px">
      <a-tag color="green">通过: {{ stats.pass }}</a-tag>
      <a-tag color="red">不通过: {{ stats.fail }}</a-tag>
      <a-tag>不适用: {{ stats.na }}</a-tag>
      <a-tag color="default">待评估: {{ stats.pending }}</a-tag>
      <span style="color: #999">共 {{ stats.total }} 项</span>
    </a-space>

    <!-- 操作按钮 -->
    <a-space style="margin-bottom: 16px">
      <a-button type="primary" @click="handleSave">保存评估</a-button>
      <a-button @click="handleExport">导出 PDF 报告</a-button>
    </a-space>

    <!-- 评估表格 -->
    <a-table
      :data-source="allItems"
      :columns="columns"
      :pagination="{ pageSize: 50 }"
      size="small"
      :scroll="{ x: 800 }"
      :row-key="(r: ChecklistItem) => r.id"
    >
      <template #bodyCell="{ column, record }">
        <!-- 评估结果 -->
        <template v-if="column.key === 'result'">
          <a-select
            :value="state.results[record.id] || 'pending'"
            :options="resultOptions"
            style="width: 100%"
            @change="(val: string) => state.results[record.id] = val"
          />
        </template>

        <!-- 备注 -->
        <template v-else-if="column.key === 'note'">
          <a-input
            :value="state.notes[record.id] || ''"
            placeholder="输入备注..."
            @change="(e: any) => state.notes[record.id] = e.target.value"
          />
        </template>
      </template>
    </a-table>
  </template>
</template>
```

**`useReducer` → `reactive` 对比：**

| React useReducer | Vue 3 reactive |
|---|---|
| `dispatch({ type: 'set_result', itemId, result })` | `state.results[itemId] = result`（直接赋值，自动响应） |
| `dispatch({ type: 'set_field', field, value })` | `state[field] = value` |
| 需要 reducer 函数的 switch-case | 不需要，直接 mutate |

---

### 6.4 管理页 `AdminView.vue` ← `AdminPage.tsx`

**核心功能：** 芯片管理（选择/创建/导入）、审查项 CRUD（新增/编辑/删除/排序）、图片上传、发布

状态复杂，建议用 **Pinia Store** 管理：

```typescript
// src/stores/admin.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  getChips, getChipChecklist, createChip, createItem, updateItem,
  deleteItem, batchSort, importExcel, uploadImage, publishChip,
  type Chip, type ChipChecklist
} from '@/api'

export const useAdminStore = defineStore('admin', () => {
  const chips = ref<Chip[]>([])
  const selectedChipId = ref<number | null>(null)
  const checklist = ref<ChipChecklist | null>(null)
  const loading = ref(false)

  async function loadChips() {
    chips.value = await getChips()
  }

  async function loadChecklist(chipId: number) {
    loading.value = true
    try {
      checklist.value = await getChipChecklist(chipId, true)  // preview=true 含草稿
    } finally {
      loading.value = false
    }
  }

  // ... 其他方法

  return { chips, selectedChipId, checklist, loading, loadChips, loadChecklist }
})
```

**管理页模板核心部分：**

```vue
<script setup lang="ts">
import { onMounted } from 'vue'
import { useAdminStore } from '@/stores/admin'
import { storeToRefs } from 'pinia'

const store = useAdminStore()
const { chips, selectedChipId, checklist, loading } = storeToRefs(store)

onMounted(() => store.loadChips())
</script>

<template>
  <h2>管理面板</h2>

  <!-- 芯片选择 -->
  <a-space style="margin-bottom: 16px">
    <a-select
      v-model:value="selectedChipId"
      :options="chips.map(c => ({ value: c.id, label: `${c.name} (${c.version})` }))"
      placeholder="选择芯片"
      style="width: 300px"
      @change="(val: number) => store.loadChecklist(val)"
    />
    <a-button type="primary" @click="showCreateChipModal = true">新增芯片</a-button>
    <a-button @click="store.reimport()">从 Excel 重新导入</a-button>
  </a-space>

  <!-- 分类和清单表格 -->
  <template v-if="checklist">
    <div v-for="cat in checklist.categories" :key="cat.id" style="margin-bottom: 24px">
      <h3>{{ cat.name }}</h3>
      <a-table
        :data-source="cat.items"
        :columns="adminColumns"
        :pagination="false"
        size="small"
      >
        <template #bodyCell="{ column, record }">
          <!-- 状态列 -->
          <template v-if="column.key === 'status'">
            <a-tag :color="record.status === 'draft' ? 'orange' : 'green'">
              {{ record.status === 'draft' ? '草稿' : '已发布' }}
            </a-tag>
          </template>
        </template>
      </a-table>
    </div>
  </template>
</template>
```

---

## 七、Composables（等价于 React Hooks）

### 7.1 `useDebounce`

```typescript
// src/composables/useDebounce.ts
import { ref, watch, type Ref } from 'vue'

export function useDebounce<T>(source: Ref<T>, delay = 300): Ref<T> {
  const debounced = ref(source.value) as Ref<T>
  let timer: ReturnType<typeof setTimeout>

  watch(source, (val) => {
    clearTimeout(timer)
    timer = setTimeout(() => { debounced.value = val }, delay)
  })

  return debounced
}
```

### 7.2 `useFetch`（通用请求封装）

```vue
<script setup lang="ts">
// 通用数据请求 composable
import { ref, type Ref } from 'vue'

export function useFetch<T>(fetcher: () => Promise<T>): {
  data: Ref<T | null>
  loading: Ref<boolean>
  error: Ref<string | null>
  execute: () => Promise<void>
} {
  const data = ref<T | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function execute() {
    loading.value = true
    error.value = null
    try {
      data.value = await fetcher()
    } catch (e: any) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  return { data, loading, error, execute }
}
</script>
```

---

## 八、纯 JS 工具函数（直接复用）

以下文件**完全不需要修改**，从 React 项目 `src/` 直接复制到 Vue 项目 `src/`：

| 文件 | 原因 |
|------|------|
| `api/index.ts` | 所有函数是纯 `fetch` 调用，与框架无关 |
| `utils/sanitize.ts` | 纯 `DOMPurify` 包装，无 React 依赖 |
| `utils/pdfReport.ts` | 纯 `jsPDF` 调用，参数是普通对象 |
| `utils/chineseFont.ts` | 纯 `fetch` + `ArrayBuffer`，无框架依赖 |

> 唯一需要检查：`chineseFont.ts` 中字体路径 `/api/fonts/` 在生产环境是否可达。

---

## 九、Vite 配置

```typescript
// vite.config.ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000',  // 开发代理，与 React 版一致
    },
  },
})
```

---

## 十、关键差异速查表

| 场景 | React | Vue 3 |
|------|-------|-------|
| 组件状态 | `useState(init)` | `ref(init)` 或 `reactive({})` |
| 副作用 | `useEffect(fn, [deps])` | `watch(source, fn)` 或 `onMounted(fn)` |
| 计算属性 | `useMemo(fn, deps)` | `computed(fn)` |
| 条件渲染 | `{cond && <Comp/>}` 或三元 | `v-if="cond"` / `v-else` |
| 列表渲染 | `{arr.map(x => <Comp/>)}` | `v-for="x in arr" :key="x.id"` |
| 事件绑定 | `onClick={fn}` | `@click="fn"` |
| 属性绑定 | `prop={value}` | `:prop="value"` |
| 双向绑定 | `value={x} onChange={setX}` | `v-model:value="x"` |
| 插槽 | `{children}` 或 `render` prop | `<template #slotName>` |
| 子组件 ref | `useRef()` + `ref={el}` | `ref="name"` + `useTemplateRef('name')` |
| 路由参数 | `useParams()` | `useRoute().params` |
| 导航 | `useNavigate()` | `useRouter().push()` |
| 全局状态 | Context / Redux / Zustand | Pinia or `provide/inject` |
| HTML 渲染 | `dangerouslySetInnerHTML` | `v-html` |
| Fragment | `<>...</>` | `<template>...</template>`（不需要额外标签） |
| Teleport | `createPortal(dom, el)` | `<Teleport to="body">` |

---

## 十一、重构顺序建议

按依赖关系从上到下：

1. **项目骨架**：`npm create vue` → 配好 Vite + TS + Router + Pinia
2. **拷贝纯 JS 文件**：`api/`、`utils/`、`composables/useDebounce.ts`
3. **App.vue + 路由**：Layout + 四个路由
4. **HomeView.vue**：最简单，验证 API 联通
5. **ChecklistView.vue**：Table + Tabs + 搜索筛选（核心渲染逻辑）
6. **AssessView.vue**：表单 + 评估 + PDF 导出
7. **AdminView.vue**：最复杂，可放在最后
8. **联调 + 测试**
