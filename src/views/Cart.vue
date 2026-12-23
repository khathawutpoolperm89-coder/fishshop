<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api } from '../api'
import { cart, total } from '../cart'

const form = reactive({ customer_name: '', phone: '', address: '' })
const sending = ref(false)
const error = ref('')
const done = ref<{ id: number; total: number } | null>(null)

async function submit() {
  sending.value = true
  error.value = ''
  try {
    const items = cart.map((l) => ({ product_id: l.product.id, qty: l.qty }))
    done.value = await api('/orders', 'POST', { ...form, items })
    cart.splice(0)
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <h2>ตะกร้าสินค้า</h2>
  <p v-if="done" class="ok">
    รับคำสั่งซื้อ #{{ done.id }} แล้ว ยอดรวม {{ done.total.toLocaleString() }} บาท ร้านจะติดต่อกลับเพื่อยืนยันการชำระเงิน
  </p>
  <p v-else-if="!cart.length">ยังไม่มีสินค้า <RouterLink to="/products">เลือกปลา</RouterLink></p>
  <template v-else>
    <div v-for="(line, i) in cart" :key="line.product.id" class="row card" style="flex-direction: row">
      <span class="grow">{{ line.product.name }} ({{ line.product.price }} บาท)</span>
      <input
        v-model.number="line.qty" type="number" min="1" :max="Math.min(line.product.stock, 100)"
        :aria-label="`จำนวน ${line.product.name}`" style="width: 90px" form="order"
      />
      <button class="alt" type="button" @click="cart.splice(i, 1)">ลบ</button>
    </div>
    <p class="price">รวม {{ total.toLocaleString() }} บาท</p>
    <form id="order" class="stack" @submit.prevent="submit">
      <label>ชื่อผู้รับ<input v-model="form.customer_name" required maxlength="80" /></label>
      <label>เบอร์โทร<input v-model="form.phone" required pattern="0[0-9]{8,9}" inputmode="tel" /></label>
      <label>ที่อยู่จัดส่ง<textarea v-model="form.address" required minlength="10" maxlength="300" rows="3" /></label>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button :disabled="sending">{{ sending ? 'กำลังส่ง…' : 'ยืนยันสั่งซื้อ' }}</button>
    </form>
  </template>
</template>
