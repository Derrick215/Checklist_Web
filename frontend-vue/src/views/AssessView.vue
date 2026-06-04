<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message, Modal } from 'ant-design-vue'
import {
  getChipChecklist, getAssessment, saveAssessment,
  type ChecklistItem, type ChipChecklist,
} from '@/api'
import { generatePdf } from '@/utils/pdfReport'

const route = useRoute()
const router = useRouter()
const chipId = computed(() => Number(route.params.id))

const chipInfo = ref<ChipChecklist | null>(null)
const allItems = ref<ChecklistItem[]>([])
const loading = ref(true)
const saving = ref(false)
const exporting = ref(false)

// reactive 直接修改即可触发响应式更新（等价 React useReducer）
const state = reactive({
  customer: '',
  project: '',
  assessor: '',
  results: {} as Record<number, string>,
  notes: {} as Record<number, string>,
})

const stats = computed(() => {
  const counts = { pass: 0, fail: 0, na: 0, pending: 0 }
  allItems.value.forEach(item => {
    const r = state.results[item.id] || 'pending'
    if (r === 'pass') counts.pass++
    else if (r === 'fail') counts.fail++
    else if (r === 'na') counts.na++
    else counts.pending++
  })
  return { ...counts, total: allItems.value.length }
})

const progress = computed(() =>
  stats.value.total > 0
    ? Math.round(((stats.value.total - stats.value.pending) / stats.value.total) * 100)
    : 0
)

onMounted(async () => {
  try {
    chipInfo.value = await getChipChecklist(chipId.value, false)
    allItems.value = chipInfo.value.categories.flatMap(c => c.items)

    const assessmentId = route.query.assessment_id
    if (assessmentId) {
      try {
        const assessment = await getAssessment(Number(assessmentId))
        state.customer = assessment.customer_name
        state.project = assessment.project_name
        state.assessor = assessment.assessor
        assessment.results.forEach(r => {
          state.results[r.item_id] = r.result
          state.notes[r.item_id] = r.notes
        })
      } catch {
        message.error('加载评估记录失败')
      }
    }
  } finally {
    loading.value = false
  }
})

async function handleSave() {
  saving.value = true
  try {
    const results = allItems.value
      .filter(item => state.results[item.id] && state.results[item.id] !== 'pending')
      .map(item => ({
        item_id: item.id,
        result: state.results[item.id],
        notes: state.notes[item.id] || '',
      }))

    const res = await saveAssessment({
      chip_id: chipId.value,
      customer_name: state.customer,
      project_name: state.project,
      assessor: state.assessor,
      results,
    })

    router.replace({ query: { assessment_id: String(res.id) } })
    message.success('评估已保存')
  } catch (e: any) {
    message.error(e.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function handleExport() {
  if (!chipInfo.value) return
  exporting.value = true
  try {
    await generatePdf(chipInfo.value, allItems.value, state)
    message.success('PDF 已导出')
  } catch (e: any) {
    Modal.error({ title: '导出失败', content: e.message })
  } finally {
    exporting.value = false
  }
}

const columns = [
  { title: '编号', dataIndex: 'code', key: 'code', width: 100 },
  { title: '审查项', dataIndex: 'item_name', key: 'item_name', width: 200 },
  { title: '所属模块', dataIndex: 'module', key: 'module', width: 100 },
  { title: '评估结果', key: 'result', width: 120 },
  { title: '备注', key: 'note', width: 200 },
]

const resultOptions = [
  { value: 'pending', label: '待评估' },
  { value: 'pass', label: '通过' },
  { value: 'fail', label: '不通过' },
  { value: 'na', label: '不适用' },
]

function onResultChange(itemId: number) {
  return (val: string) => { state.results[itemId] = val }
}

function onNoteChange(itemId: number) {
  return (e: Event) => { state.notes[itemId] = (e.target as HTMLInputElement).value }
}

function assessRowKey(record: { id: number }) {
  return record.id
}

function assessShowTotal(total: number) {
  return `共 ${total} 项`
}
</script>

<template>
  <a-spin v-if="loading" size="large" style="display: block; margin-top: 100px" />
  <div v-else-if="!chipInfo">未找到数据</div>

  <template v-else>
    <h2>{{ chipInfo.name }} - 应用审查评估</h2>

    <!-- 评估信息表单 -->
    <a-space style="margin-bottom: 16px" wrap>
      <span>客户名称:</span>
      <a-input v-model:value="state.customer" placeholder="输入客户名称" style="width: 200px" />
      <span>项目名称:</span>
      <a-input v-model:value="state.project" placeholder="输入项目名称" style="width: 200px" />
      <span>评估人:</span>
      <a-input v-model:value="state.assessor" placeholder="输入评估人" style="width: 150px" />
    </a-space>

    <!-- 进度条 + 统计 -->
    <div style="margin-bottom: 16px; padding: 12px; background: #f5f5f5; border-radius: 8px">
      <a-progress :percent="progress" style="margin-bottom: 8px" />
      <a-space>
        <a-tag color="green">通过: {{ stats.pass }}</a-tag>
        <a-tag color="red">不通过: {{ stats.fail }}</a-tag>
        <a-tag>不适用: {{ stats.na }}</a-tag>
        <a-tag color="default">待评估: {{ stats.pending }}</a-tag>
        <span style="color: #999">共 {{ stats.total }} 项</span>
      </a-space>
      <a-space style="float: right">
        <a-button type="primary" @click="handleSave" :loading="saving">保存评估</a-button>
        <a-button type="primary" @click="handleExport" :loading="exporting" size="large">
          导出 PDF 报告
        </a-button>
      </a-space>
    </div>

    <!-- 评估表格 -->
    <a-table
      :data-source="allItems"
      :columns="columns"
      :pagination="{ pageSize: 50, showTotal: assessShowTotal }"
      :scroll="{ x: 800 }"
      size="small"
      :row-key="assessRowKey"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'result'">
          <a-select
            :value="state.results[record.id] || 'pending'"
            :options="resultOptions"
            style="width: 100px"
            @change="onResultChange(record.id)"
          />
        </template>

        <template v-else-if="column.key === 'note'">
          <a-input
            :value="state.notes[record.id] || ''"
            placeholder="输入备注..."
            @change="onNoteChange(record.id)"
          />
        </template>
      </template>
    </a-table>
  </template>
</template>
