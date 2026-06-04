/**
 * 认证 Store — 管理登录状态、token、角色
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const TOKEN_KEY = 'checklist_token'

export const useAuthStore = defineStore('auth', () => {
  // ========== 状态 ==========
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const username = ref('')
  const role = ref('')

  // ========== 计算属性 ==========
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => role.value === 'admin')
  const isFae = computed(() => role.value === 'fae' || role.value === 'admin')
  const canEdit = computed(() => isFae.value) // fae 或 admin 可以编辑

  // ========== 初始化：从 localStorage 恢复 ==========
  if (token.value) {
    try {
      const payload = JSON.parse(atob(token.value.split('.')[1]))
      username.value = payload.sub || ''
      role.value = payload.role || ''
    } catch { /* token 无效，保持空状态 */ }
  }

  // ========== 登录 ==========
  function setAuth(newToken: string, user: string, userRole: string) {
    token.value = newToken
    username.value = user
    role.value = userRole
    localStorage.setItem(TOKEN_KEY, newToken)
  }

  // ========== 登出 ==========
  function logout() {
    token.value = ''
    username.value = ''
    role.value = ''
    localStorage.removeItem(TOKEN_KEY)
  }

  return { token, username, role, isLoggedIn, isAdmin, isFae, canEdit, setAuth, logout }
})
