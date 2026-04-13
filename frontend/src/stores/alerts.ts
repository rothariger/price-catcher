import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listAlerts, deleteAlert as apiDeleteAlert } from '@/services/api'

export interface Alert {
  id: number
  canonical_product: number
  canonical_product_detail: { id: number; name: string; brand: string }
  target_price: string
  is_active: boolean
  triggered_at: string | null
  created_at: string
  token: string
}

export const useAlertsStore = defineStore('alerts', () => {
  const alerts = ref<Alert[]>([])
  const loading = ref(false)

  async function fetchAlerts() {
    loading.value = true
    try {
      const data = await listAlerts()
      alerts.value = data.results ?? data
    } finally {
      loading.value = false
    }
  }

  async function removeAlert(id: number) {
    await apiDeleteAlert(id)
    alerts.value = alerts.value.filter((a) => a.id !== id)
  }

  return { alerts, loading, fetchAlerts, removeAlert }
})
