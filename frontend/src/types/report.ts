// src/types/report.ts

export type StitchedOrder = {
  order_id: number
  user_id: number
  product_id: number
  quantity: number
  total_price?: number | null
  status: string
  paid: boolean
  paid_at: string | null
}

export type RevenueByUserRow = {
  user_id: number
  total_orders: number
  total_quantity: number
  revenue: number
}

export type ReportResponse = {
  page: number
  limit: number
  total_orders: number
  orders: StitchedOrder[]              // ✅ backend trả "orders"
  revenue_by_user: RevenueByUserRow[]  // ✅ backend trả "revenue_by_user"
}