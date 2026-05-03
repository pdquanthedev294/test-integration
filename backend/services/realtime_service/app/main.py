import json
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel


app = FastAPI()


# =========================================================
# MODEL DỮ LIỆU EVENT
# Dùng để validate dữ liệu gửi từ order_api sang realtime_service
# =========================================================
class NewOrderEvent(BaseModel):
    event: str = "new_order"
    order_id: int
    user_id: int
    product_id: int
    quantity: int
    status: str = "PENDING"


# =========================================================
# QUẢN LÝ DANH SÁCH CLIENT ĐANG KẾT NỐI WEBSOCKET
# =========================================================
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """
        Chấp nhận kết nối WebSocket mới
        và đưa vào danh sách active connections
        """
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[INFO] WebSocket connected. Total clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """
        Xóa client khi ngắt kết nối
        """
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"[INFO] WebSocket disconnected. Total clients: {len(self.active_connections)}")

    async def broadcast_json(self, data: dict):
        """
        Gửi cùng một JSON tới tất cả client đang kết nối
        """
        disconnected_clients = []

        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(data))
            except Exception:
                # Nếu client chết hoặc lỗi network thì đánh dấu để xóa
                disconnected_clients.append(connection)

        for dead_client in disconnected_clients:
            self.disconnect(dead_client)


manager = ConnectionManager()


# =========================================================
# ENDPOINT HEALTHCHECK
# Dùng để test container đã chạy chưa
# =========================================================
@app.get("/health")
def health_check():
    return {"status": "ok", "service": "realtime_service"}


# =========================================================
# WEBSOCKET ENDPOINT
# Frontend sẽ connect vào đây
#
# URL nội bộ:
#   ws://realtime_service:8000/realtime/ws
#
# URL public qua Kong:
#   ws://localhost:8000/realtime/ws
# =========================================================
@app.websocket("/realtime/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)

    try:
        while True:
            # Giữ kết nối sống
            # Có thể nhận ping từ frontend nếu muốn
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"[WARN] WebSocket error: {e}")
        manager.disconnect(websocket)


# =========================================================
# ENDPOINT NỘI BỘ
# order_api sẽ gọi POST vào đây để phát sự kiện new_order
#
# Endpoint này chỉ dùng nội bộ trong Docker network,
# không cần expose ra ngoài Internet.
# =========================================================
@app.post("/internal/events/new-order")
async def publish_new_order(event: NewOrderEvent):
    payload = event.model_dump()

    print(f"[INFO] Broadcasting event: {payload}")

    await manager.broadcast_json(payload)

    return {
        "message": "Event broadcasted",
        "connected_clients": len(manager.active_connections)
    }