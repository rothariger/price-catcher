<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()

function logout() {
  auth.logout()
  router.push('/')
}
</script>

<template>
  <div class="min-h-screen bg-gray-50 flex flex-col">
    <!-- Navbar -->
    <header class="bg-white border-b border-gray-200 sticky top-0 z-50 shadow-sm">
      <nav class="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
        <RouterLink to="/" class="flex items-center gap-2 font-bold text-lg text-emerald-600">
          <span class="text-2xl">🛒</span>
          <span>PriceCatcher</span>
        </RouterLink>

        <div class="flex items-center gap-3 text-sm">
          <template v-if="auth.isLoggedIn">
            <RouterLink to="/mis-alertas" class="text-gray-600 hover:text-emerald-600 transition-colors">
              Mis alertas
            </RouterLink>
            <button @click="logout" class="text-gray-400 hover:text-red-500 transition-colors">
              Salir
            </button>
          </template>
          <template v-else>
            <RouterLink to="/login" class="text-gray-600 hover:text-emerald-600 transition-colors">
              Iniciar sesión
            </RouterLink>
            <RouterLink
              to="/registro"
              class="bg-emerald-600 text-white px-3 py-1.5 rounded-lg hover:bg-emerald-700 transition-colors"
            >
              Registrarse
            </RouterLink>
          </template>
        </div>
      </nav>
    </header>

    <!-- Main content -->
    <main class="flex-1">
      <RouterView />
    </main>

    <!-- Footer -->
    <footer class="border-t border-gray-200 py-6 text-center text-xs text-gray-400">
      PriceCatcher — Compara precios en supermercados españoles
    </footer>
  </div>
</template>
