import os
import time
import csv
import shutil
from datetime import datetime
from common.db.mysql import get_conn

# ==============================
# CẤU HÌNH CHUNG
# ==============================

# Thư mục chứa file CSV từ hệ thống legacy
INPUT_DIR = "/app/input"

# Thư mục chứa file đã xử lý xong
PROCESSED_DIR = "/app/processed"

# Thời gian chờ giữa mỗi lần quét thư mục (giây)
POLL_INTERVAL = 5


# ==============================
# HÀM CHUYỂN STRING → INT AN TOÀN
# ==============================
def safe_int(value):
    """
    Chuyển value sang số nguyên.
    Nếu value không phải số → trả về None
    Giúp tránh crash khi gặp dữ liệu bẩn.
    """
    if value is None:
        return None

    value = value.strip()  # xóa khoảng trắng

    if value.isdigit():
        return int(value)

    return None


# ==============================
# HÀM XỬ LÝ 1 FILE CSV
# ==============================
def process_inventory_file(filepath):
    """
    Đọc file CSV, validate dữ liệu,
    update tồn kho vào MySQL,
    sau đó di chuyển file sang thư mục processed.
    """

    # Kết nối database
    conn = get_conn()
    cursor = conn.cursor()

    processed = 0  # số dòng hợp lệ
    skipped = 0    # số dòng bị bỏ qua (invalid)

    # Mở file CSV
    with open(filepath, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Duyệt từng dòng trong file
        for row in reader:
            try:
                pid = safe_int(row.get("product_id"))
                qty = safe_int(row.get("quantity"))

                # Nếu thiếu dữ liệu hoặc sai format → bỏ qua
                if pid is None or qty is None:
                    skipped += 1
                    continue

                # Nếu quantity < 0 → bỏ qua
                if qty < 0:
                    skipped += 1
                    continue

                # Update tồn kho vào database
                cursor.execute(
                    "UPDATE products SET stock=%s WHERE id=%s",
                    (qty, pid)
                )

                processed += 1

            except Exception:
                # Nếu có lỗi khi xử lý dòng → bỏ qua
                skipped += 1

    # Lưu thay đổi xuống database
    conn.commit()

    # Đóng kết nối
    conn.close()

    # ==============================
    # DI CHUYỂN FILE SANG PROCESSED
    # ==============================

    # Lấy timestamp hiện tại để tránh trùng tên file
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Tạo tên file mới
    new_name = f"inventory_{ts}.csv"

    # Di chuyển file sang thư mục processed
    shutil.move(filepath, os.path.join(PROCESSED_DIR, new_name))

    # In log kết quả
    print(f"[INFO] Processed {processed} records. Skipped {skipped} invalid records.")


# ==============================
# HÀM POLLING (CHẠY LIÊN TỤC)
# ==============================
def start_polling():
    """
    Service chạy liên tục.
    Cứ mỗi POLL_INTERVAL giây sẽ kiểm tra
    thư mục INPUT_DIR xem có file CSV mới không.
    """

    print("[INFO] Legacy Adapter started...")

    # Nếu thư mục chưa tồn tại → tạo mới
    if not os.path.exists(INPUT_DIR):
        os.makedirs(INPUT_DIR)

    if not os.path.exists(PROCESSED_DIR):
        os.makedirs(PROCESSED_DIR)

    # Vòng lặp vô hạn (polling)
    while True:
        # Lấy danh sách file trong thư mục input
        file_list = os.listdir(INPUT_DIR)

        for file_name in file_list:
            # Chỉ xử lý file .csv
            if file_name.endswith(".csv"):
                full_path = os.path.join(INPUT_DIR, file_name)

                print("[INFO] Found file:", file_name)

                # Gọi hàm xử lý file
                process_inventory_file(full_path)

        # Chờ 5 giây rồi kiểm tra lại
        time.sleep(POLL_INTERVAL)


# ==============================
# ĐIỂM BẮT ĐẦU CHƯƠNG TRÌNH
# ==============================
if __name__ == "__main__":
    start_polling()