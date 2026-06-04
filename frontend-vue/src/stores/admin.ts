/**
 * 管理后台 Pinia Store
 * 管理芯片列表、当前选中芯片、审查清单数据的加载和操作
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  getChips, getChipChecklist, createChip, importExcel, publishChip,
  createItem, updateItem, deleteItem, batchSort,
  type Chip, type ChipChecklist,
} from '@/api'

export const useAdminStore = defineStore('admin', () => {
  // ========== 状态 ==========
  const chips = ref<Chip[]>([])
  const selectedChipId = ref<number | null>(null)
  const checklist = ref<ChipChecklist | null>(null)
  const loading = ref(false)

  // ========== 芯片列表 ==========
  async function loadChips() {
    chips.value = await getChips()
  }

  // ========== 加载芯片清单（preview=true 含草稿） ==========
  async function loadChecklist(chipId: number) {
    selectedChipId.value = chipId
    loading.value = true
    try {
      checklist.value = await getChipChecklist(chipId, true)
    } finally {
      loading.value = false
    }
  }

  // ========== 创建芯片 ==========
  async function addChip(name: string, version: string) {
    await createChip({ name, version: version || 'V1.0' })
    await loadChips()
  }

  // ========== 从 Excel 导入 ==========
  async function reimport() {
    loading.value = true
    try {
      await importExcel()
      await loadChips()
      if (selectedChipId.value) {
        await loadChecklist(selectedChipId.value)
      }
    } finally {
      loading.value = false
    }
  }

  // ========== 发布芯片 ==========
  async function publish(chipId: number): Promise<number> {
    const res = await publishChip(chipId)
    return res.published_count
  }

  // ========== 审查项 CRUD（操作后自动刷新） ==========
  async function addItem(data: Record<string, unknown>) {
    await createItem(data)
    if (selectedChipId.value) await loadChecklist(selectedChipId.value)
  }

  async function editItem(itemId: number, data: Record<string, unknown>) {
    await updateItem(itemId, data)
    if (selectedChipId.value) await loadChecklist(selectedChipId.value)
  }

  async function removeItem(itemId: number) {
    await deleteItem(itemId)
    if (selectedChipId.value) await loadChecklist(selectedChipId.value)
  }

  async function sortItems(items: { id: number; sort_order: number }[]) {
    await batchSort(items)
    if (selectedChipId.value) await loadChecklist(selectedChipId.value)
  }

  // ========== 计算属性：草稿数量 ==========
  function draftCount(): number {
    if (!checklist.value) return 0
    return checklist.value.categories.reduce(
      (sum, cat) => sum + cat.items.filter(i => i.status === 'draft').length,
      0
    )
  }

  return {
    chips, selectedChipId, checklist, loading,
    loadChips, loadChecklist,
    addChip, reimport, publish,
    addItem, editItem, removeItem, sortItems,
    draftCount,
  }
})
