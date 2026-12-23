import { computed, reactive, watch } from 'vue'
import type { Product } from './api'

export interface Line {
  product: Product
  qty: number
}

function load(): Line[] {
  try {
    return JSON.parse(localStorage.getItem('cart') ?? '[]')
  } catch {
    return []
  }
}

export const cart = reactive<Line[]>(load())
watch(cart, () => localStorage.setItem('cart', JSON.stringify(cart)), { deep: true })

export const count = computed(() => cart.reduce((n, l) => n + l.qty, 0))
export const total = computed(() => cart.reduce((n, l) => n + l.qty * l.product.price, 0))

export function add(product: Product) {
  const line = cart.find((l) => l.product.id === product.id)
  if (!line) cart.push({ product, qty: 1 })
  else if (line.qty < Math.min(product.stock, 100)) line.qty++
}
