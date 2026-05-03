import { useCallback, useEffect, useMemo, useState } from "react"
import { fetchReport } from "@/services/reportService"
import type { ReportResponse } from "@/types/report"

export function useReportStore() {
  const [data, setData] = useState<ReportResponse | null>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)

  const [page, setPage] = useState<number>(1)
  const [limit, setLimit] = useState<number>(20)

  const totalPages = useMemo(() => {
    if (!data) return 1
    return Math.max(1, Math.ceil(data.total_orders / limit))
  }, [data, limit])

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetchReport(page, limit)
      setData(res)
    } catch (err: unknown) {
      if (err instanceof Error) setError(err.message)
      else setError("Failed to load report")
    } finally {
      setLoading(false)
    }
  }, [page, limit])

  useEffect(() => {
    load()
  }, [load])

  return {
    data,
    loading,
    error,
    page,
    limit,
    totalPages,
    setPage,
    setLimit,
    reload: load,
  }
}