import cv2
import os
from datetime import datetime, timedelta

# RTSP 串流網址（請自行更換）
rtsp_url = 'rtsp://ai:user1234@192.168.133.200:554/Streaming/Channels/601?transportmode=unicast'

# 建立資料夾儲存圖片
output_dir = "pic"
os.makedirs(output_dir, exist_ok=True)

# 開啟 RTSP 串流
cap = cv2.VideoCapture(rtsp_url)

if not cap.isOpened():
    print("無法連接 RTSP 串流")
    exit()

# 記錄上次儲存時間
last_save_time = datetime.now() - timedelta(minutes=5)  # 確保一開始就能存第一張

while True:
    ret, frame = cap.read()
    if not ret:
        print("串流中斷或無法讀取")
        break

    # 取得當前時間
    now = datetime.now()

    # 檢查是否超過 5 分鐘
    if (now - last_save_time) >= timedelta(minutes=5):
        timestamp_str = now.strftime("%Y%m%d_%H%M")
        filename = os.path.join(output_dir, f"{timestamp_str}.jpg")
        cv2.imwrite(filename, frame)
        print(f"已儲存圖片：{filename}")
        last_save_time = now

    # （可選）顯示畫面
    cv2.imshow("RTSP Stream", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 清除資源
cap.release()
cv2.destroyAllWindows()