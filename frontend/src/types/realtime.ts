// src/types/realtime.ts

export type RealtimeOrderEvent = {
  event: "new_order"
  order_id: number
  user_id: number
  product_id: number
  quantity: number
  status: string
}