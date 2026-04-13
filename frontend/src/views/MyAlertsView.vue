<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAlertsStore } from '@/stores/alerts'
import { useAuthStore } from '@/stores/auth'
import LoadingSpinner from '@/components/LoadingSpinner.vue'

const alertsStore = useAlertsStore()
const auth = useAuthStore()
const router = useRouter()

onMounted(() => alertsStore.fetchAlerts())

function fmt(price: string) {
  return Number(price).toFixed(2) + '€'
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: 'numeric' })
}
</script>

<template>
  <div class="max-w-3xl mx-auto px-4 py-10">
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-gray-800">Mis alertas</h1>
      <span class="text-sm text-gray-400">{{ auth.user?.username }}</span>
    </div>

    <LoadingSpinner v-if="alertsStore.loading" />

    <div v-else-if="alertsStore.alerts.length === 0" class="text-center py-16 text-gray-400">
      <p class="text-4xl mb-3">🔕</p>
      <p>Todavía no tienes alertas creadas.</p>
      <RouterLink to="/" class="text-emerald-600 hover:underline text-sm mt-2 inline-block">
        Busca un producto
      </RouterLink>
    </div>

    <div v-else class="space-y-3">
      <div
        v-for="alert in alertsStore.alerts"
        :key="alert.id"
        class="bg-white rounded-2xl border border-gray-200 shadow-sm p-5 flex items-center justify-between gap-4"
      >
        <div class="flex-1 min-w-0">
          <RouterLink
            :to="{ name: 'producto', params: { id: alert.canonical_product } }"
            class="font-semibold text-gray-800 hover:text-emerald-600 truncate block"
          >
            {{ alert.canonical_product_detail?.name || 'Producto' }}
          </RouterLink>
          <div class="flex items-center gap-3 mt-1 text-sm text-gray-500">
            <span>Objetivo: <strong class="text-emerald-600">{{ fmt(alert.target_price) }}</strong></span>
            <span class="text-gray-300">·</span>
            <span>{{ fmtDate(alert.created_at) }}</span>
            <span
              v-if="!alert.is_active"
              class="bg-orange-100 text-orange-600 text-xs px-2 py-0.5 rounded-full"
            >
              Disparada
            </span>
          </div>
        </div>

        <button
          @click="alertsStore.removeAlert(alert.id)"
          class="text-gray-300 hover:text-red-400 transition-colors shrink-0"
          title="Eliminar alerta"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6M9 7V4h6v3m-9 0h12" />
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>
