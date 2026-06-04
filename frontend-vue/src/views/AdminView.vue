<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { PlusOutlined, ImportOutlined, DeleteOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import { type ChecklistItem, type Revision, type UserInfo, getRevisions, createRevision, updateRevision, deleteRevision, listUsers, registerUser, deleteUserApi } from '@/api'
import { useAdminStore } from '@/stores/admin'
import { useAuthStore } from '@/stores/auth'
import { storeToRefs } from 'pinia'
import ItemForm from '@/components/ItemForm.vue'

// ========== Store ==========
const store = useAdminStore()
const auth = useAuthStore()
const { chips, selectedChipId, checklist, loading } = storeToRefs(store)

onMounted(() => { store.loadChips(); if (auth.isAdmin) loadUsers() })

function onChipSelect(val: unknown) {
  if (val != null) store.loadChecklist(val as number)
}

// ========== 本地 UI 状态 ==========
const newChipModal = ref(false)
const newChipName = ref('')
const newChipVersion = ref('')

const editItemModal = ref(false)
const editingItem = ref<ChecklistItem | null>(null)
const publishing = ref(false)

// ========== 修订记录 ==========
const revisions = ref<Revision[]>([])
const revModal = ref(false)
const editingRev = ref<Revision | null>(null)
const revForm = ref({ version: '', rev_date: '', changes: '' })

watch(selectedChipId, async (id) => {
  if (id) {
    try {
      revisions.value = await getRevisions(id)
    } catch { revisions.value = [] }
  } else {
    revisions.value = []
  }
}, { immediate: true })

function openNewRev() {
  editingRev.value = null
  revForm.value = { version: '', rev_date: '', changes: '' }
  revModal.value = true
}

function openEditRev(rev: Revision) {
  editingRev.value = rev
  revForm.value = { version: rev.version, rev_date: rev.rev_date, changes: rev.changes }
  revModal.value = true
}

async function handleSaveRev() {
  if (!selectedChipId.value) return
  try {
    if (editingRev.value?.id) {
      await updateRevision(editingRev.value.id, revForm.value)
      message.success('修订记录已更新')
    } else {
      await createRevision({ chip_id: selectedChipId.value, ...revForm.value })
      message.success('修订记录已新增')
    }
    revModal.value = false
    revisions.value = await getRevisions(selectedChipId.value)
  } catch {
    message.error('保存失败')
  }
}

async function handleDeleteRev(id: number) {
  try {
    await deleteRevision(id)
    message.success('已删除')
    revisions.value = await getRevisions(selectedChipId.value!)
  } catch {
    message.error('删除失败')
  }
}

// ========== 用户管理（仅 admin） ==========
const users = ref<UserInfo[]>([])
const userModal = ref(false)
const newUsername = ref('')
const newPassword = ref('')
const newRole = ref('customer')

async function loadUsers() {
  try { users.value = await listUsers() } catch { /* 权限不足时静默失败 */ }
}

async function handleAddUser() {
  if (!newUsername.value || !newPassword.value) {
    message.warning('请填写用户名和密码')
    return
  }
  try {
    await registerUser({ username: newUsername.value, password: newPassword.value, role: newRole.value })
    message.success('用户已创建')
    userModal.value = false
    newUsername.value = ''
    newPassword.value = ''
    newRole.value = 'customer'
    await loadUsers()
  } catch (e: any) {
    message.error(e.message || '创建失败')
  }
}

async function handleDeleteUser(id: number) {
  try {
    await deleteUserApi(id)
    message.success('已删除')
    await loadUsers()
  } catch (e: any) {
    message.error(e.message || '删除失败')
  }
}

const userColumns = [
  { title: 'ID', dataIndex: 'id', key: 'id', width: 60 },
  { title: '用户名', dataIndex: 'username', key: 'username', width: 150 },
  { title: '角色', dataIndex: 'role', key: 'role', width: 100 },
  { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 160 },
  { title: '操作', key: 'user_actions', width: 80 },
]

function userRowKey(u: { id: number }) { return u.id }

// ========== 芯片操作 ==========
async function handleCreateChip() {
  if (!newChipName.value.trim()) return
  await store.addChip(newChipName.value.trim(), newChipVersion.value.trim())
  newChipModal.value = false
  newChipName.value = ''
  newChipVersion.value = ''
  message.success('芯片已创建')
}

async function handleImport() {
  try {
    await store.reimport()
    message.success('导入完成')
  } catch {
    message.error('导入失败')
  }
}

async function handlePublishAll() {
  if (!selectedChipId.value) return
  publishing.value = true
  try {
    const count = await store.publish(selectedChipId.value)
    message.success(`已发布 ${count} 项变更`)
    await store.loadChecklist(selectedChipId.value)
  } catch {
    message.error('发布失败')
  } finally {
    publishing.value = false
  }
}

// ========== 审查项操作 ==========
function openNewItem() {
  editingItem.value = {
    id: 0, code: '', item_name: '', module: '', priority: '',
    item_type: '', version: '', detail_desc: '', pin_desc: '',
    reference_doc: '', item_date: '', images: [], extra_fields: null, sort_order: 0,
  } as ChecklistItem
  editItemModal.value = true
}

async function handleSaveItem(values: Record<string, unknown>) {
  if (editingItem.value?.id) {
    await store.editItem(editingItem.value.id, values)
    message.success('已保存（草稿）')
  } else {
    await store.addItem(values)
    message.success('已新增（草稿）')
  }
  editItemModal.value = false
}

async function handleDeleteItem(itemId: number) {
  await store.removeItem(itemId)
  message.success('已删除')
}

// ========== 排序 ==========
async function handleSortUp(item: ChecklistItem, items: ChecklistItem[]) {
  const idx = items.findIndex(i => i.id === item.id)
  if (idx <= 0) return
  const newItems = [...items]
  ;[newItems[idx - 1], newItems[idx]] = [newItems[idx], newItems[idx - 1]]
  await store.sortItems(newItems.map((it, i) => ({ id: it.id, sort_order: i })))
}

async function handleSortDown(item: ChecklistItem, items: ChecklistItem[]) {
  const idx = items.findIndex(i => i.id === item.id)
  if (idx >= items.length - 1) return
  const newItems = [...items]
  ;[newItems[idx], newItems[idx + 1]] = [newItems[idx + 1], newItems[idx]]
  await store.sortItems(newItems.map((it, i) => ({ id: it.id, sort_order: i })))
}

// ========== 草稿数 ==========
function draftCount() {
  if (!checklist.value) return 0
  return checklist.value.categories.reduce(
    (sum, cat) => sum + cat.items.filter(i => i.status === 'draft').length,
    0
  )
}

// ========== 表格列定义 ==========
const adminColumns = [
  { title: '编号', dataIndex: 'code', key: 'code', width: 100 },
  { title: '审查项', dataIndex: 'item_name', key: 'item_name', width: 200 },
  { title: '模块', dataIndex: 'module', key: 'module', width: 100 },
  { title: '优先级', dataIndex: 'priority', key: 'priority', width: 80 },
  { title: '版本', dataIndex: 'version', key: 'version', width: 70 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 70 },
  { title: '操作', key: 'actions', width: 200 },
]

const revColumns = [
  { title: '版本', dataIndex: 'version', key: 'version', width: 100 },
  { title: '修订日期', dataIndex: 'rev_date', key: 'rev_date', width: 120 },
  { title: '修订内容', dataIndex: 'changes', key: 'changes' },
  { title: '状态', dataIndex: 'status', key: 'rev_status', width: 70 },
  { title: '操作', key: 'rev_actions', width: 150 },
]
</script>

<template>
  <div>
    <h2>管理后台</h2>

    <!-- 工具栏 -->
    <a-space style="margin-bottom: 16px" wrap>
      <a-select
        placeholder="选择芯片"
        :value="selectedChipId"
        :options="chips.map(c => ({ value: c.id, label: `${c.name} (${c.version})` }))"
        style="width: 200px"
        @change="onChipSelect"
      />
      <a-button @click="newChipModal = true">
        <template #icon><PlusOutlined /></template>
        新增芯片
      </a-button>
      <a-button @click="handleImport">
        <template #icon><ImportOutlined /></template>
        从 Excel 重新导入
      </a-button>

      <template v-if="selectedChipId && checklist">
        <a-button type="primary" @click="openNewItem">
          <template #icon><PlusOutlined /></template>
          新增检查项
        </a-button>
        <a-button type="primary" danger :loading="publishing" @click="handlePublishAll">
          全量发布{{ draftCount() > 0 ? ` (${draftCount()} 项待发布)` : '' }}
        </a-button>
      </template>
    </a-space>

    <!-- 内容区 -->
    <a-spin v-if="loading" size="large" style="display: block; margin-top: 40px" />

    <template v-else-if="checklist">
      <div v-for="cat in checklist.categories" :key="cat.id" style="margin-bottom: 24px">
        <h3>{{ cat.name }} ({{ cat.items.length }} 项)</h3>
        <a-table
          :data-source="cat.items.map((item, idx) => ({ ...item, key: item.id, _idx: idx }))"
          :columns="adminColumns"
          size="small"
          :pagination="{ pageSize: 50 }"
          :scroll="{ x: 900 }"
        >
          <template #bodyCell="{ column, record }">
            <!-- 优先级 -->
            <template v-if="column.key === 'priority'">
              <a-tag :color="record.priority === '必须' ? 'red' : 'blue'">{{ record.priority }}</a-tag>
            </template>

            <!-- 状态 -->
            <template v-else-if="column.key === 'status'">
              <a-tag :color="record.status === 'draft' ? 'orange' : 'green'">
                {{ record.status === 'draft' ? '草稿' : '已发布' }}
              </a-tag>
            </template>

            <!-- 操作 -->
            <template v-else-if="column.key === 'actions'">
              <a-space>
                <a-button size="small" @click="editingItem = record; editItemModal = true">编辑</a-button>
                <a-button
                  size="small"
                  :disabled="record._idx === 0"
                  @click="handleSortUp(record, cat.items)"
                >
                  上移
                </a-button>
                <a-button
                  size="small"
                  :disabled="record._idx >= cat.items.length - 1"
                  @click="handleSortDown(record, cat.items)"
                >
                  下移
                </a-button>
                <a-popconfirm title="确认删除?" @confirm="handleDeleteItem(record.id)">
                  <a-button size="small" danger>
                    <template #icon><DeleteOutlined /></template>
                  </a-button>
                </a-popconfirm>
              </a-space>
            </template>
          </template>
        </a-table>
      </div>

      <!-- 修订记录管理 -->
      <div style="margin-top: 32px">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0">变更记录</h3>
          <a-button size="small" @click="openNewRev">
            <template #icon><PlusOutlined /></template>
            新增
          </a-button>
        </div>
        <a-table
          :data-source="revisions"
          :columns="revColumns"
          size="small"
          :pagination="false"
          :row-key="(r: any) => r.id"
          bordered
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'rev_status'">
              <a-tag :color="record.status === 'draft' ? 'orange' : 'green'">
                {{ record.status === 'draft' ? '草稿' : '已发布' }}
              </a-tag>
            </template>
            <template v-else-if="column.key === 'rev_actions'">
              <a-space>
                <a-button size="small" @click="openEditRev(record)">编辑</a-button>
                <a-popconfirm title="确认删除?" @confirm="handleDeleteRev(record.id)">
                  <a-button size="small" danger>
                    <template #icon><DeleteOutlined /></template>
                  </a-button>
                </a-popconfirm>
              </a-space>
            </template>
          </template>
        </a-table>
      </div>
    </template>

    <div v-else style="color: #999; margin-top: 40px; text-align: center">选择芯片开始管理</div>

    <!-- ========== 用户管理（仅管理员可见） ========== -->
    <div v-if="auth.isAdmin" style="margin-top: 48px; padding-top: 24px; border-top: 2px solid #f0f0f0">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">用户管理</h3>
        <a-button size="small" @click="userModal = true">
          <template #icon><PlusOutlined /></template>
          新增用户
        </a-button>
      </div>
      <a-table
        :data-source="users"
        :columns="userColumns"
        size="small"
        :pagination="false"
        :row-key="userRowKey"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'role'">
            <a-tag :color="record.role === 'admin' ? 'red' : record.role === 'fae' ? 'blue' : 'default'">
              {{ record.role === 'admin' ? '管理员' : record.role === 'fae' ? 'FAE' : '客户' }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'user_actions'">
            <a-popconfirm title="确认删除?" @confirm="handleDeleteUser(record.id)">
              <a-button size="small" danger>
                <template #icon><DeleteOutlined /></template>
              </a-button>
            </a-popconfirm>
          </template>
        </template>
      </a-table>
    </div>

    <!-- ========== 新增用户弹窗 ========== -->
    <a-modal title="新增用户" :open="userModal" @ok="handleAddUser" @cancel="userModal = false">
      <a-space direction="vertical" style="width: 100%">
        <div>用户名 <a-input v-model:value="newUsername" placeholder="登录用户名" /></div>
        <div>密码 <a-input-password v-model:value="newPassword" placeholder="初始密码" /></div>
        <div>角色
          <a-select v-model:value="newRole" style="width: 100%">
            <a-select-option value="customer">客户（只读）</a-select-option>
            <a-select-option value="fae">FAE（可编辑）</a-select-option>
            <a-select-option value="admin">管理员</a-select-option>
          </a-select>
        </div>
      </a-space>
    </a-modal>

    <!-- ========== 新增芯片模态框 ========== -->
    <a-modal title="新增芯片" :open="newChipModal" @ok="handleCreateChip" @cancel="newChipModal = false">
      <a-space direction="vertical" style="width: 100%">
        <div>芯片型号 <a-input v-model:value="newChipName" placeholder="如 YTM32B2xxx" /></div>
        <div>版本 <a-input v-model:value="newChipVersion" placeholder="V1.0" /></div>
      </a-space>
    </a-modal>

    <!-- ========== 编辑/新增检查项模态框 ========== -->
    <a-modal
      :title="editingItem?.id ? '编辑检查项' : '新增检查项'"
      :open="editItemModal"
      width="700px"
      :footer="null"
      @cancel="editItemModal = false"
    >
      <ItemForm
        v-if="editingItem"
        :key="editingItem.id"
        :item="editingItem"
        :category-id="checklist?.categories[0]?.id || 0"
        :chip-name="checklist?.name || ''"
        @save="handleSaveItem"
        @cancel="editItemModal = false"
      />
    </a-modal>

    <!-- ========== 修订记录编辑模态框 ========== -->
    <a-modal
      :title="editingRev?.id ? '编辑变更记录' : '新增变更记录'"
      :open="revModal"
      @ok="handleSaveRev"
      @cancel="revModal = false"
    >
      <a-space direction="vertical" style="width: 100%">
        <div>版本 <a-input v-model:value="revForm.version" placeholder="如 V1.2" /></div>
        <div>修订日期 <a-input v-model:value="revForm.rev_date" placeholder="如 2026.06.04" /></div>
        <div>修订内容 <a-textarea v-model:value="revForm.changes" :rows="4" placeholder="描述本次修订内容" /></div>
      </a-space>
    </a-modal>
  </div>
</template>
