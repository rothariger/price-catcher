<script setup lang="ts">
import { ref } from 'vue'
import { createAlert, createAnonymousAlert } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{
  canonicalId: number
  currentBestPrice?: string | null
}>()

const auth = useAuthStore()
const email = ref('')
const targetPrice = ref(props.currentBestPrice ? String(Number(props.currentBestPrice).toFixed(2)) : '')
const loading = ref(false)
const success = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  if (!targetPrice.value) { error.value = 'Introduce un precio objetivo.'; return }

  loading.value = true
  try {
    if (auth.isLoggedIn) {
      await createAlert({ canonical_product: props.canonicalId, target_price: targetPrice.value })
    } else {
      if (!email.value) { error.value = 'Introduce tu email para recibir la alerta.'; return }
      await createAnonymousAlert({
        email: email.value,
        canonical_product: props.canonicalId,
        target_price: targetPrice.value,
      })
    }
    success.value = true
  } catch (e: any) {
    const data = e?.response?.data
    if (typeof data === 'object') {
      error.value = Object.values(data).flat().join(' ')
    } else {
      error.value = 'Error al crear la alerta.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="bg-white rounded-2xl border border-gray-200 p-6 shadow-sm">
    <h3 class="font-semibold text-gray-800 mb-4">🔔 Crear alerta de precio</h3>

    <div v-if="success" class="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg px-4 py-3 text-sm">
      ✅ Alerta creada.
      <span v-if="!auth.isLoggedIn"> Te enviaremos un email cuando el precio baje.</span>
    </div>

    <form v-else @submit.prevent="submit" class="space-y-4">
      <div v-if="!auth.isLoggedIn">
        <label class="block text-sm text-gray-600 mb-1">Tu email</label>
        <input
          v-model="email"
          type="email"
          placeholder="tu@email.com"
          required
          class="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
        />
      </div>

      <div>
        <label class="block text-sm text-gray-600 mb-1">Avísame cuando baje de</label>
        <div class="relative">
          <input
            v-model="targetPrice"
            type="number"
            step="0.01"
            min="0.01"
            placeholder="1.99"
            required
            class="w-full border border-gray-300 rounded-lg pl-3 pr-8 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
          />
          <span class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm">€</span>
        </div>
      </div>

      <div v-if="error" class="text-red-600 text-sm">{{ error }}</div>

      <button
        type="submit"
        :disabled="loading"
        class="w-full bg-emerald-600 text-white py-2.5 rounded-lg text-sm font-semibold hover:bg-emerald-700 transition-colors disabled:opacity-50"
      >
        {{ loading ? 'Creando...' : 'Crear alerta' }}
      </button>

      <p v-if="!auth.isLoggedIn" class="text-xs text-gray-400 text-center">
        Sin registro. Recibirás un email con el link para cancelar.
      </p>
    </form>
  </div>
</template>
