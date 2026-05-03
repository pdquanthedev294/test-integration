import os
import time
import pandas as pd
import numpy as np
from fastapi import FastAPI, Query
from sqlalchemy import create_engine, text
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Cho phép frontend (Vite) gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# 1) Tạo kết nối DB (SQLAlchemy)
# -----------------------------
def create_mysql_engine():
    """
    Tạo engine kết nối MySQL.
    Dùng ENV từ docker-compose.yml để không hardcode.
    """
    host = os.getenv("MYSQL_HOST", "mysql")
    db = os.getenv("MYSQL_DATABASE", "webstore")
    user = os.getenv("MYSQL_USER", "root")
    pwd = os.getenv("MYSQL_ROOT_PASSWORD", "123456")
    port = os.getenv("MYSQL_PORT", "3306")

    # Dùng driver pymysql
    url = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}"
    return create_engine(url)


def create_postgres_engine():
    """
    Tạo engine kết nối PostgreSQL.
    """
    host = os.getenv("POSTGRES_HOST", "postgres")
    db = os.getenv("POSTGRES_DB", "finance")
    user = os.getenv("POSTGRES_USER", "postgres")
    pwd = os.getenv("POSTGRES_PASSWORD", "123456")
    port = os.getenv("POSTGRES_PORT", "5432")

    url = f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}"
    return create_engine(url)


def wait_db(engine, name: str):
    """
    DB trong docker đôi khi lên chậm.
    Hàm này sẽ thử connect nhiều lần cho tới khi OK.
    """
    while True:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"[INFO] {name} connected.")
            return
        except Exception as e:
            print(f"[WARN] {name} not ready ({e}). Retry in 5s...")
            time.sleep(5)


# Tạo engine 1 lần khi service start
mysql_engine = create_mysql_engine()
pg_engine = create_postgres_engine()

# Chờ DB sẵn sàng
wait_db(mysql_engine, "MySQL")
wait_db(pg_engine, "Postgres")


# ----------------------------------------
# 2) Endpoint: GET /api/report (pagination)
# ----------------------------------------
@app.get("/api/report")
def get_report(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=200),
):
    """
    Dashboard report:
    - Lấy orders từ MySQL (có phân trang)
    - Lấy payments từ Postgres
    - Ghép (stitch) theo order_id
    - Tính tổng doanh thu theo user (top 20)
    """

    # -------------------------
    # A) Orders (MySQL - phân trang)
    # -------------------------
    offset = (page - 1) * limit

    # NOTE: phải SELECT total_price để tính revenue (trước bạn bị KeyError vì thiếu cột này)
    orders_sql = f"""
        SELECT
            id AS order_id,
            user_id,
            product_id,
            quantity,
            total_price,
            status
        FROM orders
        ORDER BY id DESC
        LIMIT {limit} OFFSET {offset}
    """
    orders_df = pd.read_sql(orders_sql, mysql_engine)

    # Đếm tổng orders để frontend tính total pages
    total_df = pd.read_sql("SELECT COUNT(*) AS total FROM orders", mysql_engine)
    total_orders = int(total_df.iloc[0]["total"])

    # -------------------------
    # B) Payments (Postgres)
    # -------------------------
    payments_df = pd.read_sql(
        """
        SELECT order_id, paid_at
        FROM payments
        """,
        pg_engine,
    )

    # -------------------------
    # C) Stitching: merge theo order_id
    # Giữ tất cả orders, nếu chưa có payment thì paid_at = NaN
    # -------------------------
    merged = pd.merge(orders_df, payments_df, on="order_id", how="left")

    # Tạo cột paid (boolean) cho dễ hiển thị
    merged["paid"] = merged["paid_at"].notna()

    # -------------------------
    # D) Revenue by user (tính trên toàn bộ orders, không chỉ 1 page)
    # -------------------------
    orders_all_df = pd.read_sql(
        """
        SELECT
            id AS order_id,
            user_id,
            quantity,
            total_price
        FROM orders
        """,
        mysql_engine,
    )

    merged_all = pd.merge(orders_all_df, payments_df, on="order_id", how="left")

    revenue_by_user = (
        merged_all.groupby("user_id")
        .agg(
            total_orders=("order_id", "count"),
            total_quantity=("quantity", "sum"),
            revenue=("total_price", "sum"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
        .head(20)
    )

    # -------------------------
    # E) Trả JSON (NaN -> None để JSON sạch)
    # -------------------------
    merged = merged.replace([np.nan, np.inf, -np.inf], None)
    revenue_by_user = revenue_by_user.replace([np.nan, np.inf, -np.inf], None)

    return {
        "page": page,
        "limit": limit,
        "total_orders": total_orders,
        "orders": merged.to_dict(orient="records"),
        "revenue_by_user": revenue_by_user.to_dict(orient="records"),
    }