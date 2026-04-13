<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getAlertByToken, cancelAlertByToken } from '@/services/api'
import LoadingSpinner from '@/components/LoadingSpinner.vue'

interface AlertDetail {
  id: number
  email: string
  canonical_product_detail: { id: number; name: string; brand: string }
  target_price: string
  is_active: boolean
  triggered_at: string | null
  created_at: string
}

const route = useRoute()
const token = route.params.token as string

const alert = ref<AlertDetail | null>(null)
const loading = ref(true)
const cancelling = ref(false)
const cancelled = ref(false)
const error = ref('')

onMounted(async () => {
  try {
    alert.value = await getAlertByToken(token)
  } catch {
    error.value = 'No se encontró la alerta. El link puede ser incorrecto o ya expiró.'
  } finally {
    loading.value = false
  }
})

async function cancel() {
  cancelling.value = true
  try {
    await cancelAlertByToken(token)
    cancelled.value = true
    if (alert.value) alert.value.is_active = false
  } catch {
    error.value = 'Error al cancelar la alerta.'
  } finally {
    cancelling.value = false
  }
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: 'numeric' })
}
</script>

<template>
  <div class="max-w-lg mx-auto px-4 py-16">
    <LoadingSpinner v-if="loading" />

    <div v-else-if="error" class="text-center">
      <p class="text-5xl mb-4">🔗</p>
      <p class="text-gray-600">{{ error }}</p>
    </div>

    <div v-else-if="alert" class="bg-white rounded-2xl border border-gray-200 shadow-sm p-8 text-center space-y-5">
      <div v-if="cancelled || !alert.is_active">
        <p class="text-5xl mb-3">✅</p>
        <h1 class="text-xl font-bold text-gray-800">Alerta cancelada</h1>
        <p class="text-sm text-gray-500">
          Ya no recibirás notificaciones para
          <strong>{{ alert.canonical_product_detail?.name }}</strong>.
        </p>
      </div>

      <div v-else class="space-y-5">
        <p class="text-5xl">🔔</p>
        <h1 class="text-xl font-bold text-gray-800">Gestionar alerta</h1>

        <div class="bg-gray-50 rounded-xl p-4 text-sm text-left space-y-2">
          <div class="flex justify-between">
            <span class="text-gray-500">Producto</span>
            <span class="font-medium text-gray-800">{{ alert.canonical_product_detail?.name }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-gray-500">Precio objetivo</span>
            <span class="font-semibold text-emerald-600">{{ Number(alert.target_price).toFixed(2) }}€</span>
          </div>
          <div class="flex justify-between">
            <span class="text-gray-500">Creada</span>
            <span>{{ fmtDate(alert.created_at) }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-gray-500">Estado</span>
            <span class="text-emerald-600 font-medium">Activa</span>
          </div>
        </div>

        <button
          @click="cancel"
          :disabled="cancelling"
          class="w-full border border-red-300 text-red-600 py-2.5 rounded-lg text-sm font-medium hover:bg-red-50 transition-colors disabled:opacity-50"
        >
          {{ cancelling ? 'Cancelando...' : 'Cancelar esta alerta' }}
        </button>
      </div>
    </div>
  </div>
</template>
