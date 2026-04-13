<script setup lang="ts">
import SearchBar from '@/components/SearchBar.vue'
</script>

<template>
  <div>
    <!-- Hero -->
    <section class="bg-gradient-to-b from-emerald-600 to-emerald-700 text-white py-16 px-4">
      <div class="max-w-2xl mx-auto text-center">
        <h1 class="text-3xl font-bold mb-3">Compara precios en supermercados</h1>
        <p class="text-emerald-100 mb-8 text-base">
          Busca cualquier producto y recibe un email cuando baje de precio — sin registro.
        </p>
        <SearchBar />
      </div>
    </section>

    <!-- How it works -->
    <section class="max-w-4xl mx-auto px-4 py-14">
      <h2 class="text-xl font-semibold text-gray-700 text-center mb-10">¿Cómo funciona?</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div class="text-center">
          <div class="text-4xl mb-3">🔍</div>
          <h3 class="font-semibold text-gray-800 mb-1">Busca</h3>
          <p class="text-sm text-gray-500">
            Escribe el nombre del producto. Vemos si está en Mercadona, Lidl, Carrefour y más.
          </p>
        </div>
        <div class="text-center">
          <div class="text-4xl mb-3">📊</div>
          <h3 class="font-semibold text-gray-800 mb-1">Compara</h3>
          <p class="text-sm text-gray-500">
            Consulta el precio actual en cada super y el historial para ver la tendencia.
          </p>
        </div>
        <div class="text-center">
          <div class="text-4xl mb-3">🔔</div>
          <h3 class="font-semibold text-gray-800 mb-1">Alerta</h3>
          <p class="text-sm text-gray-500">
            Pon el precio objetivo y te avisamos por email cuando cualquier super lo alcance.
          </p>
        </div>
      </div>
    </section>

    <!-- Supermarkets -->
    <section class="bg-white border-t border-gray-100 py-10 px-4">
      <div class="max-w-3xl mx-auto text-center">
        <p class="text-sm text-gray-400 mb-4 uppercase tracking-wide">Supermercados incluidos</p>
        <div class="flex flex-wrap justify-center gap-6 text-sm font-medium text-gray-600">
          <span>🟢 Mercadona</span>
          <span>🔵 Lidl</span>
          <span>🔴 Dia</span>
          <span>🟠 Carrefour</span>
          <span>🟣 Alcampo</span>
        </div>
      </div>
    </section>
  </div>
</template>

