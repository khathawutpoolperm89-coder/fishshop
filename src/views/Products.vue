<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api, categories, type Category, type Product } from '../api'
import { add, cart } from '../cart'
import FishArt from '../components/FishArt.vue'

const products = ref<Product[]>([])
const search = ref('')
const category = ref<Category | ''>('')
const loading = ref(true)
const error = ref('')

const shown = computed(() =>
  products.value.filter(
    (p) => (!category.value || p.category === category.value) && p.name.includes(search.value.trim()),
  ),
)
const inCart = (id: number) => cart.find((l) => l.product.id === id)?.qty ?? 0

onMounted(async () => {
  try {
    products.value = await api<Product[]>('/products')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <h2>สินค้า</h2>
  <div class="row">
    <input v-model="search" type="search" placeholder="ค้นหาชื่อปลา" aria-label="ค้นหาชื่อปลา" />
    <select v-model="category" aria-label="ประเภทปลา">
      <option value="">ทุกประเภท</option>
      <option v-for="c in categories" :key="c">{{ c }}</option>
    </select>
  </div>
  <p v-if="loading">กำลังโหลด…</p>
  <p v-else-if="error" class="error">{{ error }}</p>
  <p v-else-if="!shown.length">ไม่พบปลาที่ค้นหา</p>
  <div class="grid">
    <article v-for="p in shown" :key="p.id" class="card">
      <img v-if="p.image_url" :src="p.image_url" :alt="p.name" />
      <FishArt v-else :category="p.category" />
      <h3>{{ p.name }}</h3>
      <p>{{ p.description }}</p>
      <span class="price">{{ p.price.toLocaleString() }} บาท</span>
      <small>{{ p.category }} · เหลือ {{ p.stock }}</small>
      <button :disabled="inCart(p.id) >= Math.min(p.stock, 100)" @click="add(p)">
        ใส่ตะกร้า<span v-if="inCart(p.id)"> ({{ inCart(p.id) }})</span>
      </button>
    </article>
  </div>
</template>
