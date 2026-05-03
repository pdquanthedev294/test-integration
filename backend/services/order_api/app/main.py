# ---------------------------------------------------------
# FastAPI dùng để tạo REST API
# ---------------------------------------------------------
import os

import requests
from fastapi import FastAPI, HTTPException

# ---------------------------------------------------------
# Schema validate request
# ---------------------------------------------------------
from common.schemas.order import OrderCreate, OrderMessage

# ---------------------------------------------------------
# Kết nối MySQL
# ---------------------------------------------------------
from common.db.mysql import get_mysql_conn

# ---------------------------------------------------------
# Publish message vào RabbitMQ
# ---------------------------------------------------------
from common.mq.rabbitmq import publish_message


app = FastAPI()


# =========================================================
# URL nội bộ của realtime_service trong Docker network
# =========================================================
REALTIME_EVENT_URL = os.getenv(
    "REALTIME_EVENT_URL",
    "http://realtime_service:8000/internal/events/new-order"
)


def notify_realtime_new_order(order_id: int, user_id: int, product_id: int, quantity: int):
    """
    Gửi sự kiện sang realtime_service.

    Đây là best-effort / fire-and-forget:
    - nếu realtime_service đang lỗi thì order vẫn tạo thành công
    - không để realtime làm ảnh hưởng flow chính
    """
    payload = {
        "event": "new_order",
        "order_id": order_id,
        "user_id": user_id,
        "product_id": product_id,
        "quantity": quantity,
        "status": "PENDING"
    }

    try:
        requests.post(REALTIME_EVENT_URL, json=payload, timeout=2)
        print(f"[INFO] Realtime event sent for order #{order_id}")
    except Exception as e:
        print(f"[WARN] Failed to send realtime event for order #{order_id}: {e}")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "order_api"}


@app.post("/api/orders")
def create_order(order: OrderCreate):
    """
    Flow:
    1. Validate dữ liệu đầu vào
    2. Lấy giá sản phẩm từ products
    3. Tính total_price
    4. Insert order vào MySQL với status=PENDING
    5. Publish message sang RabbitMQ
    6. Gửi sự kiện realtime new_order
    7. Trả response ngay cho client
    """

    conn = get_mysql_conn()
    cur = conn.cursor(dictionary=True)

    try:
        # -------------------------------------------------
        # Kiểm tra sản phẩm có tồn tại không
        # -------------------------------------------------
        cur.execute(
            "SELECT id, price FROM products WHERE id = %s",
            (order.product_id,)
        )
        product = cur.fetchone()

        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # -------------------------------------------------
        # Tính tổng tiền đơn hàng
        # -------------------------------------------------
        total_price = product["price"] * order.quantity

        # -------------------------------------------------
        # Insert order vào MySQL
        # -------------------------------------------------
        cur.execute(
            """
            INSERT INTO orders (user_id, product_id, quantity, total_price, status)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (order.user_id, order.product_id, order.quantity, total_price, "PENDING")
        )

        order_id = cur.lastrowid
        conn.commit()

    finally:
        cur.close()
        conn.close()

    # -----------------------------------------------------
    # Publish message vào RabbitMQ
    # -----------------------------------------------------
    msg = OrderMessage(
        order_id=order_id,
        user_id=order.user_id,
        product_id=order.product_id,
        quantity=order.quantity
    ).model_dump()

    publish_message(msg)

    # -----------------------------------------------------
    # Gửi sự kiện realtime
    # Không làm fail request chính nếu realtime lỗi
    # -----------------------------------------------------
    notify_realtime_new_order(
        order_id=order_id,
        user_id=order.user_id,
        product_id=order.product_id,
        quantity=order.quantity
    )

    return {
        "message": "Order received",
        "order_id": order_id
    }