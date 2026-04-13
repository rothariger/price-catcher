<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { searchCanonical } from '@/services/api'
import { useDebounceFn } from '@vueuse/core'

interface CanonicalResult {
  id: number
  name: string
  brand: string
  variant: string
  size: string
  current_best_price: string | null
}

const query = ref('')
const results = ref<CanonicalResult[]>([])
const loading = ref(false)
const showDropdown = ref(false)
const router = useRouter()

const doSearch = useDebounceFn(async () => {
  if (query.value.trim().length < 2) {
    results.value = []
    return
  }
  loading.value = true
  try {
    const data = await searchCanonical(query.value)
    results.value = data.results ?? data
    showDropdown.value = true
  } finally {
    loading.value = false
  }
}, 300)

watch(query, doSearch)

function select(item: CanonicalResult) {
  showDropdown.value = false
  query.value = ''
  router.push({ name: 'producto', params: { id: item.id } })
}

function onBlur() {
  setTimeout(() => { showDropdown.value = false }, 150)
}

function label(item: CanonicalResult) {
  const parts = [item.brand, item.name, item.variant, item.size].filter(Boolean)
  return parts.join(' · ')
}
</script>

<template>
  <div class="relative w-full">
    <div class="relative">
      <input
        v-model="query"
        type="text"
        placeholder="Busca un producto (ej: Coca-Cola Zero)"
        class="w-full pl-4 pr-12 py-3 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-400 text-gray-800 bg-white shadow-sm text-base"
        @focus="() => { if (results.length) showDropdown = true }"
        @blur="onBlur"
      />
      <div class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
        <svg v-if="!loading" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
            d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
        </svg>
        <div v-else class="w-5 h-5 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    </div>

    <!-- Dropdown results -->
    <ul
      v-if="showDropdown && results.length"
      class="absolute z-50 w-full bg-white border border-gray-200 rounded-xl shadow-lg mt-1 overflow-hidden"
    >
      <li
        v-for="item in results"
        :key="item.id"
        class="flex items-center justify-between px-4 py-3 hover:bg-emerald-50 cursor-pointer transition-colors"
        @mousedown="select(item)"
      >
        <span class="text-sm text-gray-800">{{ label(item) }}</span>
        <span v-if="item.current_best_price" class="text-sm font-semibold text-emerald-600 ml-4 shrink-0">
          {{ Number(item.current_best_price).toFixed(2) }}€
        </span>
      </li>
    </ul>

    <p v-if="showDropdown && !loading && query.length >= 2 && results.length === 0"
       class="absolute z-50 w-full bg-white border border-gray-200 rounded-xl shadow-lg mt-1 px-4 py-3 text-sm text-gray-400">
      Sin resultados para "{{ query }}"
    </p>
  </div>
</template>
