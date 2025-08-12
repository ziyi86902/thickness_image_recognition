import cv2
import multiprocessing as mp
from datetime import datetime
import time
import os, shutil, json
import numpy as np
from datetime import timedelta
import configparser, json
from skimage.metrics import structural_similarity as ssim



def calculate_ssim_hsv(imageA, imageB):
    # 将图像从 BGR 转换为 HSV
    hsvA = cv2.cvtColor(imageA, cv2.COLOR_BGR2HSV)
    hsvB = cv2.cvtColor(imageB, cv2.COLOR_BGR2HSV)
    
    # 分割图像为 HSV 通道
    channelsA = cv2.split(hsvA)
    channelsB = cv2.split(hsvB)
    
    # 初始化 SSIM 总和
    ssim_total = 0
    
    # 计算每个通道的 SSIM 并累加
    for cA, cB in zip(channelsA, channelsB):
        ssim_total += ssim(cA, cB)
        
    # 计算 SSIM 的均值
    ssim_mean = ssim_total / len(channelsA)
    
    return ssim_mean

def check_start(frame, image, points):

    # 将帧转换为灰度
    gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 建立一个单通道黑色遮罩（灰度图）
    mask = np.zeros(gray_frame.shape, dtype=np.uint8)
    cv2.fillPoly(mask, [points], 255)  # 用白色填充多边形

    # 使用遮罩与原始 BGR 图像相交，只留下多边形区域  // image 已有
    masked_roi_frame = cv2.bitwise_and(frame, frame, mask=mask)
    masked_image = cv2.bitwise_and(image, image, mask=mask)

    # 计算边界矩形
    x, y, w, h = cv2.boundingRect(points)

    # 裁剪图像及遮罩
    cropped_frame = masked_roi_frame[y:y+h, x:x+w]
    cropped_image = masked_image[y:y+h, x:x+w]

    ssim_mean = calculate_ssim_hsv(cropped_frame, cropped_image)     # SSIM计算 (BGR）

    return ssim_mean

def read_frames(video_path, frame_queue, stop_event):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("RTSP stream 无法开启")
        stop_event.set()
        return
    
    while not stop_event.is_set():
        ret, frame = cap.read()
        if not ret:
            print("抓取帧失败，停止")
            stop_event.set()
            break
        frame_queue.put(frame)
        time.sleep(0.03)  # 控制读取速率
    cap.release()

def process_frames(frame_queue, processed_queue, stop_event, email_list):

    image = cv2.imread('sample.jpg')  # Read as BGR image
    points = np.array([[0, 400], [300, 350], [1125, 450], [1000, 720], [0, 720]])

    frame_count = 0
    fps_start_time = time.time()
    fps = 0

    while not stop_event.is_set():
        if not frame_queue.empty():
            BGR_frame = frame_queue.get()
            origin_frame = BGR_frame.copy()

            # 參數設置
            height, width = BGR_frame.shape[:2] # 取得影像高度與寬度
            thickness = 5                     # 矩形框的厚度
            text_position = (1000, 80)  # 定义文本位置，在图像右上角的偏移
            text_position_alarm = (1000, 110)  # 定义文本位置，在图像右上角的偏移
            top_left_corner = (0, 0) # 設定左上角與右下角
            bottom_right_corner = (width - 1, height - 1)  # -1 是為了避免超出邊界
            rectangle_color_green = (0, 255, 0)     # BGR格式: 綠色
            rectangle_color_red = (0, 0, 255)     # BGR格式: 紅色
            rectangle_color_orange = (0, 165, 255)  # BGR格式: 橘色

            ssim_mean = check_start(BGR_frame, image, points)

            # # FPS Calculation
            # frame_count += 1
            # fps_end_time = time.time()
            # if fps_end_time - fps_start_time >= 1:
            #     fps = frame_count / (fps_end_time - fps_start_time)
            #     frame_count = 0
            #     fps_start_time = fps_end_time
            #     print(f"FPS: {fps:.2f}")

            if ssim_mean >= 0.75:
                print(f"料桿達指定位置 , SSIM Score (BGR): {ssim_mean:.4f}")

                cv2.rectangle(BGR_frame, top_left_corner, bottom_right_corner, rectangle_color_green, thickness)
                cv2.putText(BGR_frame, 'start recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_green, thickness=2)

            else:
                # 畫整個影像的橘色框
                cv2.rectangle(BGR_frame, top_left_corner, bottom_right_corner, rectangle_color_orange, thickness)
                cv2.putText(BGR_frame, 'stop recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_orange, thickness=2)
                print(f"料桿尚未達指定位置 , SSIM Score (BGR): {ssim_mean:.4f}")

            processed_queue.put((origin_frame, BGR_frame))

def display_frames(processed_queue, stop_event):
    while not stop_event.is_set():
        if not processed_queue.empty():
            origin, processed = processed_queue.get()
            cv2.imshow("Original", origin)
            cv2.imshow("Processed", processed)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                stop_event.set()
                break
    print("Display stopped")
    cv2.destroyAllWindows()



# 主程式啟動多進程
if __name__ == "__main__":

    config = configparser.ConfigParser()
    with open("config.ini", encoding="utf-8") as config_file:
        config.read_file(config_file)
    email_list = json.loads(config.get("Settings", "email_list"))
    video_path = "rtsp://ai:user1234@192.168.133.200:554/Streaming/Channels/601?transportmode=unicast"
   
    frame_queue = mp.Queue()
    processed_queue = mp.Queue()
    stop_event = mp.Event()

    read_proc = mp.Process(target=read_frames, args=(video_path, frame_queue, stop_event))
    process_proc = mp.Process(target=process_frames, args=(frame_queue, processed_queue, stop_event, email_list))
    display_proc = mp.Process(target=display_frames, args=(processed_queue, stop_event))

    read_proc.start()
    process_proc.start()
    display_proc.start()
    display_proc.join()


    # 确保所有进程都能强制结束
    stop_event.set()
    read_proc.terminate()
    process_proc.terminate()
    display_proc.terminate()

    read_proc.join()
    process_proc.join()
    display_proc.join()

    print("所有进程结束")