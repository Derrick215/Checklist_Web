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

// ========== 导航守卫：未登录跳转登录页 ==========
router.beforeEach((to, _from) => {
  const token = localStorage.getItem('checklist_token')
  if (to.name !== 'login' && !token) {
    return { name: 'login' }
  }
  // 已登录时访问登录页 → 跳回首页
  if (to.name === 'login' && token) {
    return { name: 'home' }
  }
  return true
})

export default router
