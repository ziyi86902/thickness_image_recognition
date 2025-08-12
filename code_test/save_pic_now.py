import cv2
import time


# === 設定 RTSP 串流位址 ===
rtsp_url = 'rtsp://ai:user1234@192.168.133.200:554/Streaming/Channels/601?transportmode=unicast'
cap = cv2.VideoCapture(rtsp_url)

# === 建立一個變數用來儲存目前 frame ===
current_frame = None

# === 滑鼠點擊事件：儲存目前影像 ===
def click_event(event, x, y, flags, param):
    global current_frame
    if event == cv2.EVENT_LBUTTONDOWN:
        print(f"點擊位置：({x}, {y})")

        # 儲存圖片
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"clicked_{timestamp}.jpg"
        if current_frame is not None:
            cv2.imwrite(filename, current_frame)
            print(f"已儲存影像為 {filename}")

# 設定滑鼠回呼
cv2.namedWindow('RTSP Stream')
cv2.setMouseCallback('RTSP Stream', click_event)

while True:
    ret, frame = cap.read()
    if not ret:
        print("讀取失敗，請檢查 RTSP 連線")
        break

    current_frame = frame.copy()  # 儲存當下的 frame 供滑鼠使用
    cv2.imshow('RTSP Stream', frame)

    if cv2.waitKey(1) & 0xFF == 27:  # 按下 ESC 離開
        break

cap.release()
cv2.destroyAllWindows()

