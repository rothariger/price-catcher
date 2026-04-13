import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin, register as apiRegister, getMe } from '@/services/api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<{ id: number; username: string; email: string } | null>(null)
  const isLoggedIn = computed(() => !!user.value)

  async function init() {
    const token = localStorage.getItem('access_token')
    if (!token) return
    try {
      user.value = await getMe()
    } catch {
      logout()
    }
  }

  async function login(username: string, password: string) {
    const data = await apiLogin(username, password)
    localStorage.setItem('access_token', data.access)
    localStorage.setItem('refresh_token', data.refresh)
    user.value = await getMe()
  }

  async function register(username: string, email: string, password: string) {
    await apiRegister(username, email, password)
    await login(username, password)
  }

  function logout() {
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  return { user, isLoggedIn, init, login, register, logout }
})
