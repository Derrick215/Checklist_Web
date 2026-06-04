<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { loginApi } from '@/api'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const username = ref('')
const password = ref('')

async function handleLogin() {
  if (!username.value || !password.value) {
    message.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const res = await loginApi(username.value, password.value)
    auth.setAuth(res.access_token, res.username, res.role)
    message.success(`欢迎，${res.username}`)
    router.replace('/')
  } catch (e: any) {
    message.error(e.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div style="display: flex; justify-content: center; align-items: center; min-height: 60vh">
    <div style="width: 360px; padding: 32px; background: #fff; border-radius: 8px; box-shadow: 0 2px 12px rgba(0,0,0,.08)">
      <h2 style="text-align: center; margin-bottom: 24px">登录</h2>
      <a-space direction="vertical" style="width: 100%" size="middle">
        <a-input v-model:value="username" placeholder="用户名" size="large" @press-enter="handleLogin" />
        <a-input-password v-model:value="password" placeholder="密码" size="large" @press-enter="handleLogin" />
        <a-button type="primary" :loading="loading" block size="large" @click="handleLogin">登 录</a-button>
      </a-space>
    </div>
  </div>
</template>
