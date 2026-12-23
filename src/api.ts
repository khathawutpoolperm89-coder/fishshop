export type Category = 'น้ำจืด' | 'ทะเล' | 'สวยงาม'
export const categories: Category[] = ['น้ำจืด', 'ทะเล', 'สวยงาม']

export interface ProductInput {
  name: string
  category: Category
  price: number
  stock: number
  description: string
  image_url: string
}
export interface Product extends ProductInput {
  id: number
}
export type Status = 'new' | 'paid' | 'shipped' | 'cancelled'
export interface Order {
  id: number
  customer_name: string
  phone: string
  address: string
  total: number
  status: Status
  items: { product_id: number; name: string; price: number; qty: number }[]
}

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message)
  }
}

export async function api<T>(path: string, method = 'GET', body?: unknown, token = ''): Promise<T> {
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`
  const isForm = body instanceof FormData
  if (body && !isForm) headers['Content-Type'] = 'application/json'

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: isForm ? body : body ? JSON.stringify(body) : undefined,
  })
  if (res.status === 204) return undefined as T
  const data = await res.json().catch(() => null)
  if (!res.ok || data === null) {
    const detail = typeof data?.detail === 'string' ? data.detail : 'ข้อมูลไม่ถูกต้องหรือเชื่อมต่อไม่ได้'
    throw new ApiError(detail, res.status)
  }
  return data as T
}
