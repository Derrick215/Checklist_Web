<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const selectedKey = computed(() => {
  if (route.path.startsWith('/admin')) return ['admin']
  if (route.path === '/login') return ['login']
  return ['home']
})

function handleMenuClick(info: { key: string }) {
  if (info.key === 'home') router.push('/')
  else if (info.key === 'admin') router.push('/admin')
}

function handleLogout() {
  auth.logout()
  router.push('/login')
}

// 动态菜单：管理员和 FAE 看到管理入口，客户只能看到首页
const menuItems = computed(() => {
  const items = [{ key: 'home', label: '首页' }]
  if (auth.canEdit) {
    items.push({ key: 'admin', label: '管理' })
  }
  return items
})
</script>

<template>
  <a-layout style="min-height: 100vh">
    <a-layout-header style="display: flex; align-items: center">
      <div style="color: #fff; font-size: 18px; font-weight: 600; margin-right: 40px">
        云途半导体 · 应用审查清单
      </div>

      <!-- 已登录时显示菜单和用户信息 -->
      <template v-if="auth.isLoggedIn">
        <a-menu
          theme="dark"
          mode="horizontal"
          :selected-keys="selectedKey"
          :items="menuItems"
          style="flex: 1"
          @click="handleMenuClick"
        />
        <a-space style="color: #fff; margin-left: auto">
          <span style="font-size: 13px; opacity: .85">{{ auth.username }}</span>
          <a-tag :color="auth.isAdmin ? 'red' : auth.isFae ? 'blue' : 'default'">
            {{ auth.isAdmin ? '管理员' : auth.isFae ? 'FAE' : '客户' }}
          </a-tag>
          <a-button type="text" style="color: #fff" @click="handleLogout">退出</a-button>
        </a-space>
      </template>
    </a-layout-header>
    <a-layout-content style="padding: 24px; max-width: 1400px; margin: 0 auto; width: 100%">
      <router-view />
    </a-layout-content>
  </a-layout>
</template>
