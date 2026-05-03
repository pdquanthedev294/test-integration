import os
import time
import mysql.connector


def get_conn():
    """
    Hàm tạo kết nối tới MySQL.
    Hàm này đọc thông tin kết nối từ biến môi trường (environment variables)
    được cấu hình trong docker-compose.yml.

    Nếu MySQL chưa sẵn sàng (ví dụ container MySQL khởi động chậm),
    hàm sẽ retry sau mỗi 5 giây cho đến khi kết nối thành công.
    """

    # Lấy thông tin kết nối từ environment variables
    # Nếu không tồn tại thì dùng giá trị mặc định bên phải
    host = os.getenv("MYSQL_HOST", "mysql")          # Tên service MySQL trong docker-compose
    user = os.getenv("MYSQL_USER", "root")           # User mặc định là root
    password = os.getenv("MYSQL_ROOT_PASSWORD", "123456")  # Password root
    database = os.getenv("MYSQL_DATABASE", "webstore")     # Tên database
    port = int(os.getenv("MYSQL_PORT", "3306"))      # Port MySQL trong container


    # Vòng lặp retry kết nối MySQL
    # Điều này rất quan trọng khi chạy Docker vì
    # MySQL có thể mất 10-20s để khởi động
    while True:
        try:
            # Thử tạo kết nối tới MySQL
            conn = mysql.connector.connect(
                host=host,
                user=user,
                password=password,
                database=database,
                port=port,
            )

            # Nếu kết nối thành công thì trả về connection
            return conn

        except Exception as e:
            # Nếu kết nối thất bại thì in cảnh báo
            print(f"[WARN] MySQL not ready ({e}). Retry in 5s...")

            # Chờ 5 giây rồi thử lại
            time.sleep(5)


# -------------------------------------------------------
# Alias function
# -------------------------------------------------------
# Một số module (ví dụ Module 2: Order API / Worker)
# import hàm với tên get_mysql_conn().
#
# Để tránh sửa lại toàn bộ code cũ (Module 1 đang dùng get_conn),
# ta tạo một hàm alias gọi lại get_conn().
#
# Như vậy:
# - Module 1 dùng get_conn()
# - Module 2 dùng get_mysql_conn()
# đều hoạt động bình thường.
# -------------------------------------------------------

def get_mysql_conn():
    return get_conn()