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
  chips.value.filter(
    (c) =>
      c.name.toLowerCase().includes(debouncedSearch.value.toLowerCase()) ||
      (c.full_name || '').toLowerCase().includes(debouncedSearch.value.toLowerCase())
  )
)

function goToChecklist(chip: Chip) {
  router.push({ name: 'checklist', params: { id: chip.id } })
}
</script>

<template>
  <!-- 加载中 -->
  <a-spin v-if="loading" size="large" style="display: block; margin-top: 100px" />

  <template v-else>
    <h1 style="margin-bottom: 24px">芯片应用审查清单</h1>

    <!-- 搜索框 -->
    <a-input
      v-model:value="search"
      placeholder="搜索芯片型号..."
      style="margin-bottom: 24px; max-width: 400px"
      allow-clear
    >
      <template #prefix>
        <SearchOutlined />
      </template>
    </a-input>

    <!-- 芯片卡片网格 -->
    <a-row :gutter="[16, 16]">
      <a-col v-for="chip in filtered" :key="chip.id" :xs="24" :sm="12" :md="8" :lg="6">
        <a-card hoverable @click="goToChecklist(chip)" style="cursor: pointer">
          <h3 style="margin-bottom: 8px">{{ chip.name }}</h3>
          <a-tag color="blue">{{ chip.version }}</a-tag>
          <a-tag v-for="cat in chip.categories" :key="cat.name">{{ cat.name }}: {{ cat.count }} 项</a-tag>
          <div v-if="chip.publish_date" style="margin-top: 8px; color: #999; font-size: 12px">
            发布日期: {{ chip.publish_date }}
          </div>
        </a-card>
      </a-col>
    </a-row>

    <!-- 空结果 -->
    <div v-if="filtered.length === 0" style="text-align: center; color: #999; margin-top: 60px">
      未找到匹配的芯片
    </div>
  </template>
</template>
