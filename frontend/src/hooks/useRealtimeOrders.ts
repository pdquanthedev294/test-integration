import { useCallback, useEffect, useRef, useState } from "react"
import type { RealtimeOrderEvent } from "@/types/realtime"

type UseRealtimeOrdersResult = {
  connected: boolean
  pendingRealtimeCount: number
  lastEvent: RealtimeOrderEvent | null
  resetRealtimeCount: () => void
}

export default function useRealtimeOrders(): UseRealtimeOrdersResult {
  const socketRef = useRef<WebSocket | null>(null)

  const [connected, setConnected] = useState<boolean>(false)
  const [pendingRealtimeCount, setPendingRealtimeCount] = useState<number>(0)
  const [lastEvent, setLastEvent] = useState<RealtimeOrderEvent | null>(null)

  useEffect(() => {
    const wsUrl = "ws://localhost:8000/realtime/ws?apikey=noah-secret-key"
    const socket = new WebSocket(wsUrl)

    socketRef.current = socket

    socket.onopen = () => {
      console.log("[WS] Connected")
      setConnected(true)
      socket.send("ping")
    }

    socket.onmessage = (event: MessageEvent<string>) => {
      try {
        const data = JSON.parse(event.data) as RealtimeOrderEvent

        if (data.event === "new_order") {
          setLastEvent(data)
          setPendingRealtimeCount((prev) => prev + 1)
        }
      } catch (error) {
        console.error("[WS] Invalid message:", error)
      }
    }

    socket.onclose = () => {
      console.log("[WS] Disconnected")
      setConnected(false)
    }

    socket.onerror = (error: Event) => {
      console.error("[WS] Error:", error)
    }

    return () => {
      if (socketRef.current) {
        socketRef.current.close()
      }
    }
  }, [])
  const resetRealtimeCount = useCallback(() => {
    setPendingRealtimeCount(0)
  }, [])

  return {
    connected,
    pendingRealtimeCount,
    lastEvent,
    resetRealtimeCount,
  }
}