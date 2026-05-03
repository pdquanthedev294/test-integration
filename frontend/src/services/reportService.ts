import api from "@/lib/axios"
import type { ReportResponse } from "@/types/report"

export async function fetchReport(page: number, limit: number) {
  const res = await api.get<ReportResponse>("/report", {
    params: { page, limit },
  })
  return res.data
}