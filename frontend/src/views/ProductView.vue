<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { getCanonical, getCanonicalPriceHistory } from '@/services/api'
import LoadingSpinner from '@/components/LoadingSpinner.vue'
import AlertForm from '@/components/AlertForm.vue'

interface PriceBySupermarket {
  supermarket: string
  supermarket_slug: string
  current_price: string | null
  is_on_offer: boolean
  offer_description: string
}

interface CanonicalDetail {
  id: number
  ean: string
  name: string
  brand: string
  variant: string
  size: string
  current_best_price: string | null
  all_time_low: string | null
  prices_by_supermarket: PriceBySupermarket[]
}

interface Snapshot {
  id: number
  price: string
  unit_price: string | null
  is_on_offer: boolean
  captured_at: string
  product: { supermarket: string; supermarket_slug: string }
}

const route = useRoute()
const canonical = ref<CanonicalDetail | null>(null)
const history = ref<Snapshot[]>([])
const loading = ref(true)
const error = ref('')

const productId = Number(route.params.id)

onMounted(async () => {
  try {
    const [detail, hist] = await Promise.all([
      getCanonical(productId),
      getCanonicalPriceHistory(productId),
    ])
    canonical.value = detail
    history.value = (hist.results ?? hist).slice(0, 60)
  } catch {
    error.value = 'No se pudo cargar el producto.'
  } finally {
    loading.value = false
  }
})

const sortedPrices = computed(() => {
  if (!canonical.value) return []
  return [...canonical.value.prices_by_supermarket]
    .filter((p) => p.current_price !== null)
    .sort((a, b) => Number(a.current_price) - Number(b.current_price))
})

const productLabel = computed(() => {
  if (!canonical.value) return ''
  return [canonical.value.brand, canonical.value.name, canonical.value.variant, canonical.value.size]
    .filter(Boolean)
    .join(' · ')
})

function fmt(price: string | null) {
  if (!price) return '—'
  return Number(price).toFixed(2) + '€'
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: 'numeric' })
}

// Simple SVG sparkline from price history
const sparkline = computed(() => {
  if (history.value.length < 2) return null
  const prices = [...history.value].reverse().map((s) => Number(s.price))
  const min = Math.min(...prices)
  const max = Math.max(...prices)
  const range = max - min || 1
  const w = 400
  const h = 80
  const pts = prices.map((p, i) => {
    const x = (i / (prices.length - 1)) * w
    const y = h - ((p - min) / range) * (h - 10) - 5
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })
  return `M ${pts.join(' L ')}`
})
</script>

<template>
  <div class="max-w-4xl mx-auto px-4 py-8">
    <LoadingSpinner v-if="loading" />

    <div v-else-if="error" class="text-red-500 text-center py-12">{{ error }}</div>

    <div v-else-if="canonical" class="space-y-8">
      <!-- Header -->
      <div>
        <p class="text-sm text-gray-400 mb-1">{{ canonical.brand }}</p>
        <h1 class="text-2xl font-bold text-gray-900">{{ canonical.name }}
          <span v-if="canonical.variant" class="text-gray-500 font-normal text-lg ml-1">{{ canonical.variant }}</span>
        </h1>
        <p class="text-gray-500 text-sm">{{ canonical.size }}</p>
        <p v-if="canonical.ean" class="text-xs text-gray-300 mt-1">EAN: {{ canonical.ean }}</p>
      </div>

      <!-- Best price banner -->
      <div v-if="canonical.current_best_price" class="bg-emerald-50 border border-emerald-200 rounded-2xl p-5 flex flex-wrap gap-6 items-center">
        <div>
          <p class="text-sm text-emerald-700 font-medium">Mejor precio ahora</p>
          <p class="text-4xl font-bold text-emerald-600">{{ fmt(canonical.current_best_price) }}</p>
        </div>
        <div v-if="canonical.all_time_low">
          <p class="text-sm text-gray-500">Mínimo histórico</p>
          <p class="text-2xl font-semibold text-gray-700">{{ fmt(canonical.all_time_low) }}</p>
        </div>
      </div>

      <!-- Comparison table -->
      <div>
        <h2 class="text-lg font-semibold text-gray-800 mb-3">Precios por supermercado</h2>
        <div class="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-sm">
          <table class="w-full text-sm">
            <thead class="bg-gray-50 text-gray-500 uppercase text-xs tracking-wide">
              <tr>
                <th class="text-left px-5 py-3">Supermercado</th>
                <th class="text-right px-5 py-3">Precio</th>
                <th class="text-left px-5 py-3">Oferta</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-100">
              <tr
                v-for="(item, idx) in sortedPrices"
                :key="item.supermarket_slug"
                :class="idx === 0 ? 'bg-emerald-50' : ''"
              >
                <td class="px-5 py-4 font-medium text-gray-800 flex items-center gap-2">
                  <span v-if="idx === 0" title="Mejor precio">🏆</span>
                  {{ item.supermarket }}
                </td>
                <td class="px-5 py-4 text-right font-bold" :class="idx === 0 ? 'text-emerald-600' : 'text-gray-700'">
                  {{ fmt(item.current_price) }}
                </td>
                <td class="px-5 py-4 text-gray-500">
                  <span v-if="item.is_on_offer" class="bg-orange-100 text-orange-700 text-xs px-2 py-0.5 rounded-full">
                    {{ item.offer_description || 'Oferta' }}
                  </span>
                </td>
              </tr>
              <tr v-for="item in canonical.prices_by_supermarket.filter(p => p.current_price === null)"
                  :key="item.supermarket_slug + '-nodata'" class="opacity-40">
                <td class="px-5 py-3 text-gray-400">{{ item.supermarket }}</td>
                <td class="px-5 py-3 text-right text-gray-400">Sin datos</td>
                <td></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Price history chart -->
      <div v-if="history.length > 1">
        <h2 class="text-lg font-semibold text-gray-800 mb-3">Historial de precios</h2>
        <div class="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm overflow-x-auto">
          <svg viewBox="0 0 400 80" class="w-full" preserveAspectRatio="none" style="min-width:300px;height:80px">
            <defs>
              <linearGradient id="sparkGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#10b981" stop-opacity="0.15"/>
                <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
              </linearGradient>
            </defs>
            <path
              v-if="sparkline"
              :d="sparkline + ' V80 H0 Z'"
              fill="url(#sparkGrad)"
            />
            <path
              v-if="sparkline"
              :d="sparkline"
              fill="none"
              stroke="#10b981"
              stroke-width="2"
              stroke-linejoin="round"
              stroke-linecap="round"
            />
          </svg>

          <!-- Last few snapshots table -->
          <div class="mt-4 overflow-x-auto">
            <table class="w-full text-xs text-gray-600">
              <thead class="text-gray-400 uppercase">
                <tr>
                  <th class="text-left py-1">Fecha</th>
                  <th class="text-left py-1">Supermercado</th>
                  <th class="text-right py-1">Precio</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-100">
                <tr v-for="snap in history.slice(0, 10)" :key="snap.id">
                  <td class="py-1.5">{{ fmtDate(snap.captured_at) }}</td>
                  <td class="py-1.5">{{ snap.product?.supermarket || '—' }}</td>
                  <td class="py-1.5 text-right font-medium">{{ fmt(snap.price) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Alert form -->
      <AlertForm :canonical-id="canonical.id" :current-best-price="canonical.current_best_price" />
    </div>
  </div>
</template>
