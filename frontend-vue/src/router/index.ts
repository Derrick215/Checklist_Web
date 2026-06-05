import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
    },
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/chip/:id',
      name: 'checklist',
      component: () => import('@/views/ChecklistView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/chip/:id/assess',
      name: 'assess',
      component: () => import('@/views/AssessView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/admin',
      name: 'admin',
      component: () => import('@/views/AdminView.vue'),
      meta: { requiresAuth: true },
    },
  ],
})

// ========== 导航守卫：未登录跳转登录页，token 过期跳转登录页 ==========
router.beforeEach((to, _from) => {
  const token = localStorage.getItem('checklist_token')
  if (to.name !== 'login' && !token) {
    return { name: 'login' }
  }

  // 已登录时访问登录页 → 跳回首页
  if (to.name === 'login' && token) {
    // 检查 token 是否过期
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      if (payload.exp && payload.exp * 1000 < Date.now()) {
        // token 已过期，清除后留在登录页
        localStorage.removeItem('checklist_token')
        return true
      }
    } catch { /* token 格式异常，留在登录页 */ }
    return { name: 'home' }
  }

  // 检查 token 是否过期（已登录访问非登录页时）
  if (token && to.name !== 'login') {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      if (payload.exp && payload.exp * 1000 < Date.now()) {
        localStorage.removeItem('checklist_token')
        return { name: 'login' }
      }
    } catch { /* 解析失败，token 无效 */ }
  }

  return true
})

export default router
