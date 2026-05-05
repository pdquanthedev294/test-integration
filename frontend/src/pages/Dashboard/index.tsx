// src/pages/Dashboard/index.tsx

import { useEffect, useRef } from "react"
import { toast } from "sonner"
import { Loader2, RefreshCw, Wifi, WifiOff, Zap } from "lucide-react"

import { useReportStore } from "@/stores/useReportStore"
import useRealtimeOrders from "@/hooks/useRealtimeOrders"

import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"

function StatusBadge({ status }: { status: string }) {
  const normalized = status.toUpperCase()
  const isDone = normalized === "COMPLETED" || normalized === "SYNCED"

  return (
    <span
      className={[
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium",
        isDone ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700",
      ].join(" ")}
    >
      {status}
    </span>
  )
}

function StatCard({
  title,
  value,
  className = "",
}: {
  title: string
  value: number
  className?: string
}) {
  return (
    <div className={`p-4 border rounded-lg bg-card ${className}`}>
      <div className="text-xs text-muted-foreground">{title}</div>
      <div className="mt-1 text-2xl font-semibold">{value}</div>
    </div>
  )
}

function RealtimeStatusCard({
  connected,
  pendingRealtimeCount,
}: {
  connected: boolean
  pendingRealtimeCount: number
}) {
  return (
    <div className="p-4 border rounded-lg bg-card border-border">
      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-xs text-muted-foreground">Realtime status</div>
          <div className="flex items-center gap-2 mt-2">
            {connected ? (
              <>
                <Wifi className="w-4 h-4 text-green-600" />
                <span className="text-sm font-medium text-green-700">Connected</span>
              </>
            ) : (
              <>
                <WifiOff className="w-4 h-4 text-red-600" />
                <span className="text-sm font-medium text-red-700">Disconnected</span>
              </>
            )}
          </div>
        </div>

        <div className="text-right">
          <div className="text-xs text-muted-foreground">New orders (realtime)</div>
          <div
            className={[
              "mt-1 text-2xl font-bold",
              pendingRealtimeCount > 0 ? "text-blue-600 animate-pulse" : "",
            ].join(" ")}
          >
            {pendingRealtimeCount}
          </div>
        </div>
      </div>
    </div>
  )
}

export const Dashboard = () => {
  const {
    data,
    loading,
    error,
    page,
    limit,
    totalPages,
    setPage,
    setLimit,
    reload,
  } = useReportStore()

  const {
    connected,
    pendingRealtimeCount,
    lastEvent,
    resetRealtimeCount,
  } = useRealtimeOrders()

  useEffect(() => {
    if (error) {
      toast.error(error)
    }
  }, [error])


  const handledOrderIdRef = useRef<number | null>(null)

  useEffect(() => {
    if (!lastEvent) return

  
    if (handledOrderIdRef.current === lastEvent.order_id) {
      return
    }

    handledOrderIdRef.current = lastEvent.order_id

    toast.success(`New order received: #${lastEvent.order_id}`)

    const timer = setTimeout(() => {
      void reload()
      resetRealtimeCount()
    }, 800)

    return () => clearTimeout(timer)
  }, [lastEvent, reload, resetRealtimeCount])

  const orders = data?.orders ?? []
  const revenue = data?.revenue_by_user ?? []

  const paidOrders = orders.filter((o) => o.paid).length
  const pendingOrders = orders.filter(
    (o) => o.status.toUpperCase() === "PENDING"
  ).length

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            Ghép dữ liệu Orders (MySQL) + Payments (Postgres) theo <b>order_id</b>
          </p>
        </div>

        <Button
          variant="outline"
          onClick={() => void reload()}
          disabled={loading}
          className="gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Reload
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4 border-border">
        <StatCard title="Total orders" value={data?.total_orders ?? 0} className="border-border"/>
        <StatCard title="Paid orders" value={paidOrders} className="border-border"/>
        <StatCard title="Pending orders" value={pendingOrders} className="border-border"/>
        <RealtimeStatusCard
          connected={connected}
          pendingRealtimeCount={pendingRealtimeCount}
          
        />
      </div>

      {/* Last realtime event */}
      {lastEvent && (
        <div className="p-4 border rounded-lg bg-card border-border">
          <div className="flex items-center gap-2 mb-2">
            <Zap className="w-4 h-4 text-blue-600" />
            <div className="font-medium">Last realtime order</div>
          </div>

          <div className="grid grid-cols-1 gap-2 text-sm text-muted-foreground md:grid-cols-5 border-border">
            <div>
              Order ID: <span className="font-medium text-foreground">{lastEvent.order_id}</span>
            </div>
            <div>
              User ID: <span className="font-medium text-foreground">{lastEvent.user_id}</span>
            </div>
            <div>
              Product ID: <span className="font-medium text-foreground">{lastEvent.product_id}</span>
            </div>
            <div>
              Quantity: <span className="font-medium text-foreground">{lastEvent.quantity}</span>
            </div>
            <div>
              Status: <span className="font-medium text-foreground">{lastEvent.status}</span>
            </div>
          </div>
        </div>
      )}

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3 border-border">
        <div className="text-sm text-muted-foreground">
          Page <b>{page}</b> / <b>{totalPages}</b>
        </div>

        <Button
          variant="outline"
          onClick={() => setPage(Math.max(1, page - 1))}
          disabled={loading || page <= 1}
        >
          Prev
        </Button>

        <Button
          variant="outline"
          onClick={() => setPage(Math.min(totalPages, page + 1))}
          disabled={loading || page >= totalPages}
        >
          Next
        </Button>

        <div className="flex items-center gap-2">
          <div className="text-sm text-muted-foreground">Limit:</div>
          <Select
            value={String(limit)}
            onValueChange={(value) => setLimit(Number(value))}
            disabled={loading}
          >
            <SelectTrigger className="w-[90px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="5">5</SelectItem>
              <SelectItem value="10">10</SelectItem>
              <SelectItem value="20">20</SelectItem>
              <SelectItem value="50">50</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {loading && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="w-4 h-4 animate-spin" />
            Loading...
          </div>
        )}
      </div>

      {/* Orders table */}
      <div className="border rounded-lg bg-card border-border">
        <div className="px-4 py-3 font-medium border-b ">Orders (stitched)</div>

        <Table className="border-border">
          <TableHeader className="border-border">
            <TableRow className="border-border">
              <TableHead>Order ID</TableHead>
              <TableHead>User</TableHead>
              <TableHead>Product</TableHead>
              <TableHead className="text-right">Qty</TableHead>
              <TableHead className="text-center">Total price</TableHead>
              <TableHead className="text-center">Status</TableHead>
              <TableHead>Paid?</TableHead>
              <TableHead>Paid at</TableHead>
            </TableRow>
          </TableHeader>

          <TableBody className="border-border">
            {!orders.length ? (
              <TableRow className="border-border">
                <TableCell colSpan={8} className="text-center text-muted-foreground border-border">
                  No data
                </TableCell>
              </TableRow>
            ) : (
              orders.map((order) => (
                <TableRow key={order.order_id} className="border-border">
                  <TableCell>{order.order_id}</TableCell>
                  <TableCell>{order.user_id}</TableCell>
                  <TableCell>{order.product_id}</TableCell>
                  <TableCell className="text-right">{order.quantity}</TableCell>
                  <TableCell className="text-center">
                    {order.total_price ?? 0}
                  </TableCell>
                  <TableCell className="text-center">
                    <StatusBadge status={order.status} />
                  </TableCell>
                  <TableCell>{order.paid ? "Yes" : "No"}</TableCell>
                  <TableCell>{order.paid_at ?? "-"}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Revenue by user */}
      <div className="border rounded-lg bg-card border-border">
        <div className="px-4 py-3 font-medium border-b">Revenue by user</div>

        <Table>
          <TableHeader>
            <TableRow className="border-border">
              <TableHead>User</TableHead>
              <TableHead className="text-right">Total orders</TableHead>
              <TableHead className="text-right">Total quantity</TableHead>
              <TableHead className="text-right">Revenue</TableHead>
            </TableRow>
          </TableHeader>

          <TableBody>
            {!revenue.length ? (
              <TableRow>
                <TableCell colSpan={4} className="text-center text-muted-foreground">
                  No data
                </TableCell>
              </TableRow>
            ) : (
              revenue.map((row) => (
                <TableRow key={row.user_id} className="border-border">
                  <TableCell>{row.user_id}</TableCell>
                  <TableCell className="text-right">{row.total_orders}</TableCell>
                  <TableCell className="text-right">{row.total_quantity}</TableCell>
                  <TableCell className="text-right">{row.revenue}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}