<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, ApiError, categories, type Order, type Product, type ProductInput, type Status } from '../api'

const statusNames: Record<Status, string> = { new: 'ใหม่', paid: 'ชำระแล้ว', shipped: 'ส่งแล้ว', cancelled: 'ยกเลิก' }
const empty: ProductInput = { name: '', category: 'น้ำจืด', price: 1, stock: 0, description: '', image_url: '' }

const token = ref(sessionStorage.getItem('token') ?? '')
const password = ref('')
const products = ref<Product[]>([])
const orders = ref<Order[]>([])
const form = reactive<ProductInput>({ ...empty })
const editing = ref<number | null>(null)
const error = ref('')
const busy = ref(false)

function logout() {
  token.value = ''
  sessionStorage.removeItem('token')
}

async function run(task: () => Promise<void>) {
  busy.value = true
  error.value = ''
  try {
    await task()
  } catch (e) {
    if (e instanceof ApiError && e.status === 401 && token.value) logout()
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

async function refresh() {
  products.value = await api<Product[]>('/products')
  orders.value = await api<Order[]>('/admin/orders', 'GET', undefined, token.value)
}

const login = () =>
  run(async () => {
    token.value = (await api<{ token: string }>('/admin/login', 'POST', { password: password.value })).token
    sessionStorage.setItem('token', token.value)
    password.value = ''
    await refresh()
  })

function reset() {
  editing.value = null
  Object.assign(form, empty)
}

function edit(p: Product) {
  editing.value = p.id
  const { name, category, price, stock, description, image_url } = p
  Object.assign(form, { name, category, price, stock, description, image_url })
}

const save = () =>
  run(async () => {
    const path = editing.value ? `/admin/products/${editing.value}` : '/admin/products'
    await api(path, editing.value ? 'PUT' : 'POST', form, token.value)
    reset()
    await refresh()
  })

const remove = (p: Product) => {
  if (!confirm(`ลบ ${p.name}?`)) return
  run(async () => {
    await api(`/admin/products/${p.id}`, 'DELETE', undefined, token.value)
    await refresh()
  })
}

function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  run(async () => {
    const body = new FormData()
    body.append('file', file)
    form.image_url = (await api<{ url: string }>('/admin/upload', 'POST', body, token.value)).url
    input.value = ''
  })
}

const setStatus = (order: Order, event: Event) => {
  const status = (event.target as HTMLSelectElement).value
  run(async () => {
    try {
      await api(`/admin/orders/${order.id}`, 'PUT', { status }, token.value)
    } finally {
      await refresh()
    }
  })
}

onMounted(() => {
  if (token.value) run(refresh)
})
</script>

<template>
  <h2>จัดการร้านค้า</h2>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <form v-if="!token" class="stack" @submit.prevent="login">
    <label>รหัสผ่านร้านค้า<input v-model="password" type="password" required autocomplete="current-password" /></label>
    <button :disabled="busy">เข้าสู่ระบบ</button>
  </form>

  <template v-else>
    <button class="alt" @click="logout">ออกจากระบบ</button>

    <h3>{{ editing ? 'แก้ไขสินค้า' : 'เพิ่มสินค้า' }}</h3>
    <form class="stack" @submit.prevent="save">
      <label>ชื่อปลา<input v-model="form.name" required maxlength="80" /></label>
      <label>ประเภท
        <select v-model="form.category"><option v-for="c in categories" :key="c">{{ c }}</option></select>
      </label>
      <label>ราคา (บาท)<input v-model.number="form.price" type="number" min="1" required /></label>
      <label>สต็อก<input v-model.number="form.stock" type="number" min="0" required /></label>
      <label>รายละเอียด<textarea v-model="form.description" maxlength="500" rows="2" /></label>
      <label>รูป (ไม่เกิน 2 MB)<input type="file" accept="image/jpeg,image/png,image/webp" @change="upload" /></label>
      <img v-if="form.image_url" :src="form.image_url" alt="ตัวอย่างรูป" width="160" />
      <div class="row">
        <button :disabled="busy">บันทึก</button>
        <button v-if="editing" type="button" class="alt" @click="reset">ยกเลิกการแก้ไข</button>
      </div>
    </form>

    <h3>สินค้าในร้าน</h3>
    <div v-for="p in products" :key="p.id" class="row">
      <span class="grow">{{ p.name }} · {{ p.price }} บาท · เหลือ {{ p.stock }}</span>
      <button class="alt" @click="edit(p)">แก้ไข</button>
      <button @click="remove(p)">ลบ</button>
    </div>

    <h3>คำสั่งซื้อ</h3>
    <p v-if="!orders.length">ยังไม่มีคำสั่งซื้อ</p>
    <article v-for="o in orders" :key="o.id" class="card" style="margin-bottom: 12px">
      <strong>#{{ o.id }} {{ o.customer_name }} ({{ o.phone }})</strong>
      <span>{{ o.address }}</span>
      <span>{{ o.items.map((i) => `${i.name} × ${i.qty}`).join(', ') }}</span>
      <span class="price">{{ o.total.toLocaleString() }} บาท</span>
      <select :value="o.status" :disabled="busy || o.status === 'cancelled'" aria-label="สถานะ" @change="setStatus(o, $event)">
        <option v-for="(label, value) in statusNames" :key="value" :value="value">{{ label }}</option>
      </select>
    </article>
  </template>
</template>
