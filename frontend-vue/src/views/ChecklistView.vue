<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { SearchOutlined } from '@ant-design/icons-vue'
import { getChipChecklist, imageUrl, type ChipChecklist } from '@/api'
import { sanitizeHtml } from '@/utils/sanitize'
import { useDebounce } from '@/composables/useDebounce'

const route = useRoute()
const router = useRouter()
const data = ref<ChipChecklist | null>(null)
const loading = ref(true)
const search = ref('')
const priorityFilter = ref('全部')
const debouncedSearch = useDebounce(search, 300)

const priorityParam = computed(() => (priorityFilter.value === '全部' ? '' : priorityFilter.value))

async function fetchChecklist() {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    data.value = await getChipChecklist(id, true, debouncedSearch.value, priorityParam.value)
  } finally {
    loading.value = false
  }
}

onMounted(fetchChecklist)
watch([debouncedSearch, priorityParam], fetchChecklist)

const priorityColors: Record<string, string> = {
  '必须': 'red',
  '推荐': 'blue',
  '高': 'orange',
}

// 动态列：根据数据中是否有 pin_desc 决定是否显示 PIN 脚列
const columns = computed(() => {
  const baseCols = [
    { title: '编号', dataIndex: 'code', key: 'code', width: 100 },
    { title: '审查项', dataIndex: 'item_name', key: 'item_name', width: 220 },
    { title: '所属模块', dataIndex: 'module', key: 'module', width: 100 },
    { title: '优先级', dataIndex: 'priority', key: 'priority', width: 80 },
    { title: '版本', dataIndex: 'version', key: 'version', width: 70 },
    { title: '详细说明', dataIndex: 'detail_desc', key: 'detail_desc' },
    { title: '参考资料', dataIndex: 'reference_doc', key: 'reference_doc', width: 150 },
  ]
  if (data.value?.categories.some(c => c.items.some(i => i.pin_desc))) {
    baseCols.splice(6, 0, { title: '关联PIN脚说明', dataIndex: 'pin_desc', key: 'pin_desc', width: 150 })
  }
  return baseCols
})

const revColumns = [
  { title: '版本', dataIndex: 'version', key: 'version', width: 100 },
  { title: '修订日期', dataIndex: 'rev_date', key: 'rev_date', width: 120 },
  { title: '修订内容', dataIndex: 'changes', key: 'changes' },
]

// 用户端只显示已发布的变更记录
const publishedRevisions = computed(() =>
  (data.value?.revisions || []).filter(r => r.status !== 'draft')
)

function goAssess() {
  router.push({ name: 'assess', params: { id: route.params.id } })
}

function rowKey(record: { id: number }) {
  return record.id
}

function showTotal(total: number) {
  return `共 ${total} 项`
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

    <!-- 修订历史（用户端只显示已发布） -->
    <div v-if="publishedRevisions.length" style="margin-bottom: 16px">
      <h4 style="margin-bottom: 8px; color: #555">变更记录</h4>
      <a-table
        :data-source="publishedRevisions"
        :columns="revColumns"
        :pagination="false"
        size="small"
        :row-key="rowKey"
        bordered
      />
    </div>

    <!-- 注意：只用 a-tab-pane，不使用 :items，避免冲突 -->
    <a-tabs>
      <template #tabBarExtraContent>
        <a-space style="margin-bottom: 16px">
          <a-input v-model:value="search" placeholder="搜索检查项..." style="width: 300px" allow-clear>
            <template #prefix><SearchOutlined /></template>
          </a-input>
          <a-select
            v-model:value="priorityFilter"
            style="width: 120px"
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

      <a-tab-pane
        v-for="cat in data.categories"
        :key="String(cat.id)"
        :tab="`${cat.name} (${cat.items.length})`"
      >
        <a-table
          :data-source="cat.items"
          :columns="columns"
          :pagination="{ pageSize: 50, showTotal }"
          :scroll="{ x: 1000 }"
          size="small"
          :row-key="rowKey"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'priority'">
              <a-tag :color="priorityColors[record.priority] || 'default'">
                {{ record.priority }}
              </a-tag>
            </template>

            <template v-else-if="column.key === 'detail_desc'">
              <div>
                <div v-html="sanitizeHtml((record.detail_desc || '').replace(/\n/g, '<br>'))" />
                <div v-if="record.images?.length" style="margin-top: 8px">
                  <img
                    v-for="(img, i) in record.images"
                    :key="i"
                    :src="imageUrl(data!.name, img)"
                    :alt="img"
                    style="max-width: 300px; margin-right: 8px; margin-bottom: 8px; border: 1px solid #eee; border-radius: 4px"
                  />
                </div>
              </div>
            </template>
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>
  </template>
</template>
