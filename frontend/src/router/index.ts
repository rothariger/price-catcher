import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
    },
    {
      path: '/producto/:id',
      name: 'producto',
      component: () => import('@/views/ProductView.vue'),
    },
    {
      path: '/alertas/cancelar/:token',
      name: 'cancelar-alerta',
      component: () => import('@/views/CancelAlertView.vue'),
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
    },
    {
      path: '/registro',
      name: 'registro',
      component: () => import('@/views/RegisterView.vue'),
    },
    {
      path: '/mis-alertas',
      name: 'mis-alertas',
      component: () => import('@/views/MyAlertsView.vue'),
      meta: { requiresAuth: true },
    },
  ],
})

router.beforeEach((to) => {
  if (to.meta.requiresAuth) {
    const auth = useAuthStore()
    if (!auth.isLoggedIn) return { name: 'login', query: { redirect: to.fullPath } }
  }
})

export default router
