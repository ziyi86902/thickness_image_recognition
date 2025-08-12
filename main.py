import cv2
import numpy as np
import shutil
import os
import configparser
import json
import time
from skimage.metrics import structural_similarity as ssim
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

def calculate_ssim(imageA, imageB):

    # 分割图像为通道
    channelsA = cv2.split(imageA)
    channelsB = cv2.split(imageB)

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

    ssim_mean = calculate_ssim(cropped_frame, cropped_image)     # SSIM计算 (BGR）

    return ssim_mean

def process_region(frame, x, y, w, h, threshold_value, min_area_threshold_white, min_area_threshold_black):
    roi = frame[y:y+h, x:x+w]  # 裁剪區域
    gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)  # 灰階處理
    _, binary_roi = cv2.threshold(gray_roi, threshold_value, 255, cv2.THRESH_BINARY)  # 二值化處理
    
    # 使用较小的内核进行开运算以去除白色噪点
    kernel_open = np.ones((3, 3), np.uint8)  # 假设噪点较小
    opened_roi = cv2.morphologyEx(binary_roi, cv2.MORPH_OPEN, kernel_open)

    # 使用闭运算填补黑色小洞
    kernel_close = np.ones((3, 3), np.uint8)
    closed_roi = cv2.morphologyEx(opened_roi, cv2.MORPH_CLOSE, kernel_close)

    # 褪去白色小噪音
    contours, _ = cv2.findContours(closed_roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    x_cols = 60
    # 根据给定条件修改 final_binary_roi 中的值
    for row in range(closed_roi.shape[0]):
        for col in range(closed_roi.shape[1]):
            # 示例条件：如果在指定的第1到第X列范围内，并且当前像素是白色
            if row < x_cols and closed_roi[row, col] == 255:
                closed_roi[row, col] = 0  # 将白色变成黑色（例如）

    # 绘制每个轮廓的点
    for contour in contours:
        area = cv2.contourArea(contour)
        # 如果轮廓面积小于阈值，则将其填充为黑色
        if area < min_area_threshold_white:
            cv2.drawContours(closed_roi, [contour], -1, (0), thickness=cv2.FILLED)
        for point in contour:
            # 计算相对于整个frame的坐标
            center = (point[0][0] + x, point[0][1] + y)
            # 在frame上绘制圆圈，每个点用小圆表示
            cv2.circle(frame, center, radius=2, color=(0, 0, 255), thickness=-1)

    # 反转图像，用于处理黑色区域
    inverted_binary_roi = cv2.bitwise_not(closed_roi)

    # 褪去黑色小噪音
    contours, _ = cv2.findContours(inverted_binary_roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area_threshold_black:
            cv2.drawContours(inverted_binary_roi, [contour], -1, (0), thickness=cv2.FILLED)

    # 再次反转，以恢复原始状态的投影
    final_binary_roi = cv2.bitwise_not(inverted_binary_roi)

    # 计算白色面积
    white_area = cv2.countNonZero(final_binary_roi)
    # 将处理后的结果转回BGR后放回原始帧中
    frame[y:y+h, x:x+w] = cv2.cvtColor(final_binary_roi, cv2.COLOR_GRAY2BGR)

    return white_area

def send_email_with_heathy_index(email_list, alarm_pic_images):
    """
    寄送一封含內嵌圖片的 HTML 郵件
    :param sender: 發件人信箱 (str)
    :param email_list: 收件人列表 (list[str])
    :param smtp_server: SMTP 伺服器位址 (str)
    :param smtp_port: SMTP 連接埠 (int)
    :param image_path: 圖片檔案路徑 (str)
    """
    
    image_path_1 = "alarm_pic/{}.jpg".format(alarm_pic_images["alarm_pic_image1"])
    image_path_2 = "alarm_pic/{}.jpg".format(alarm_pic_images["alarm_pic_image2"])
    image_path_3 = "alarm_pic/{}.jpg".format(alarm_pic_images["alarm_pic_image3"])


    sender = "lcy.ai@lcygroup.com"
    smtp_server = "192.168.0.72"
    smtp_port = 25

    # 建立郵件主體
    msg = MIMEMultipart("related")
    msg["From"] = sender
    msg["To"] = ", ".join(email_list)
    msg["Subject"] = "APRON粉床厚度異常告警信件"

    html = f"""
    <html>
      <body>
        <h2>五秒內偵測到三次APRON粉床厚度過薄 , 請相關同仁確認是否出現異常</h2>
        <p>以下為三張偵測到的異常影像：</p>
        <img src="cid:image1"><br>
        <img src="cid:image2"><br>
        <img src="cid:image3"><br>

      </body>
    </html>
    """

    msg.attach(MIMEText(html, "html"))

    # 讀取圖片並附加
    with open(image_path_1, "rb") as img_file:
        img = MIMEImage(img_file.read())
        img.add_header("Content-ID", "<image1>")
        msg.attach(img)
    
    # 讀取圖片並附加
    with open(image_path_2, "rb") as img_file:
        img = MIMEImage(img_file.read())
        img.add_header("Content-ID", "<image2>")
        msg.attach(img)

    # 讀取圖片並附加
    with open(image_path_3, "rb") as img_file:
        img = MIMEImage(img_file.read())
        img.add_header("Content-ID", "<image3>")
        msg.attach(img)

    # 寄送郵件
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.sendmail(sender, email_list, msg.as_string())
            print("APRON粉床厚度異常告警信件 寄送成功！")
    except Exception as e:
        print(f"APRON粉床厚度異常告警信件 寄送失敗：{e}")

def send_email_with_disconnected(email_list):
    """
    寄送一封含內嵌圖片的 HTML 郵件
    :param sender: 發件人信箱 (str)
    :param email_list: 收件人列表 (list[str])
    :param smtp_server: SMTP 伺服器位址 (str)
    :param smtp_port: SMTP 連接埠 (int)
    :param image_path: 圖片檔案路徑 (str)
    """
    
    sender = "lcy.ai@lcygroup.com"
    smtp_server = "192.168.0.72"
    smtp_port = 25

    # 建立郵件主體
    msg = MIMEMultipart("related")
    msg["From"] = sender
    msg["To"] = ", ".join(email_list)
    msg["Subject"] = "APRON粉床厚度影像斷線信件"

    html = f"""
    <html>
      <body>
        <h2>有出現過影像斷線的異常，請確認</h2>
      </body>
    </html>
    """

    msg.attach(MIMEText(html, "html"))
    # 寄送郵件
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.sendmail(sender, email_list, msg.as_string())
            print("讀取影像失敗")
            print("APRON粉床厚度影像斷線告警信件 寄送成功！")
    except Exception as e:
        print(f"APRON粉床厚度影像斷線告警信件 寄送失敗：{e}")

# 主程式
if __name__ == '__main__':

    # 创建 ConfigParser 对象
    config = configparser.ConfigParser()

    with open('config.ini', encoding='utf-8') as config_file:
        config.read_file(config_file)

    email_list = json.loads(config.get('Settings', 'email_list'))
    email_list_ziyi = json.loads(config.get('Settings', 'email_list_ziyi'))

    sent_alarm = False  # 記錄是否已寄送告警
    RETRY_INTERVAL = 5  # 每次重試的間隔秒數

    # RTSP流的URL
    src = 'rtsp://ai:user1234@192.168.133.200:554/Streaming/Channels/601?transportmode=unicast'
    # src = 'rtsp://ai:user1234123456789@192.168.133.200:554/Streaming/Channels/601?transportmode=unicast'
    cap = cv2.VideoCapture(src)

    # 获取SSIM图像
    image = cv2.imread('sample.jpg', cv2.IMREAD_GRAYSCALE)

    # fourcc = cv2.VideoWriter_fourcc(*'XVID')
    # fps = 20.0
    # frame_size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    # out = cv2.VideoWriter('output.avi', fourcc, fps, frame_size)

    # 建立資料夾儲存圖片
    output_dir_alarm = 'alarm_pic/'
    os.makedirs(output_dir_alarm, exist_ok=True)
    output_dir = 'pic/'
    os.makedirs(output_dir, exist_ok=True)

    # 初始化计数器和时间列表
    trigger_times = []
    trigger_limit = 3
    trigger_window = timedelta(minutes=5)
    minimum_interval = timedelta(minutes=1)

    # 記錄上次儲存時間
    last_save_time = datetime.now() - timedelta(minutes=5)  # 確保一開始就能存第一張

    while True:

        # 讀取幀
        ret, BGR_frame = cap.read()

        # 如果讀取失敗則退出
        if not ret:

            cap.release()

            if sent_alarm == False:
                send_email_with_disconnected(email_list_ziyi)
                sent_alarm = True

            time.sleep(RETRY_INTERVAL)

            # 重新建立連線,讀取幀
            cap = cv2.VideoCapture(src)
            ret, BGR_frame = cap.read()

            # 如果讀取失敗則退出
            if not ret:
                print("重新連線失敗，於五秒後重新測試")
                continue
            else:
                print("重新連線成功 !")
                continue


        # 若有寄信過,恢復寄信狀態       
        sent_alarm = False

        # 儲存原始影像的複本
        origin_frame = BGR_frame.copy()

        # 使用SSIM觀察螺桿是否到達最左側(條件一)
        points = np.array([[0, 400], [300, 350], [1125, 450], [1000, 720], [0, 720]])
        ssim_mean = check_start(BGR_frame, image, points)
        # # 使用SSIM觀察螺桿是否到達最左側(條件二)
        # points_2 = np.array([[0, 400], [330, 350], [310, 715], [0, 715]])
        # ssim_mean_2 = check_start(BGR_frame, image, points_2)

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

        # 取得當前時間
        now = datetime.now()   

        # 二值化門檻設置
        threshold_value = 165  # 175

        # 第一根桿子影像處理
        white_area_1 = process_region(BGR_frame, 441, 414, 10, 100, threshold_value, 130, 90)  # 座標 (441, 414, 10, 86)  # min_area_threshold_white = 200

        # 第二根桿子影像處理
        white_area_2 = process_region(BGR_frame, 511, 424, 7, 100, threshold_value, 75, 45)  # 座標 (511, 424, 7, 82) # min_area_threshold_white = 120

        if ssim_mean >= 0.285:

            print(f"料桿達指定位置 , SSIM Score (BGR): {ssim_mean:.4f}, 第一根桿子白色面积 ： {white_area_1:.4f}，第二根桿子白色面积 ： {white_area_2:.4f}")

            if white_area_1 <= 180 and white_area_2 <= 120:   # 200 , 145
                cv2.putText(BGR_frame, 'abnormal', text_position_alarm, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_red, thickness=2)
                cv2.rectangle(BGR_frame, top_left_corner, bottom_right_corner, rectangle_color_red, thickness)
                cv2.putText(BGR_frame, 'start recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_red, thickness=2)

                # 检查是否至少间隔一分钟
                if not trigger_times or (now - trigger_times[-1]) >= minimum_interval:
                    trigger_times.append(now)

                    timestamp_str = now.strftime("%Y%m%d_%H%M%S_%f")
                    filename = os.path.join(output_dir_alarm, f"{timestamp_str}.jpg")
                    cv2.imwrite(filename, origin_frame)
                    print(f"=== 已儲存告警圖片：{filename} ===")

                    # NAS 目的資料夾
                    nas_folder = r"\\nashz2\hz_share\AI模型数据采集\告警图片存档\alarm_pic"

                    # 確保 NAS 目的資料夾存在
                    os.makedirs(nas_folder, exist_ok=True)

                    # NAS 目標檔案完整路徑
                    dest_file = os.path.join(nas_folder, os.path.basename(filename))

                    try:
                        shutil.copy2(filename, dest_file)
                        print(f"成功複製告警圖片到 NAS：{dest_file}")
                    except Exception as e:
                        print(f"複製失敗，錯誤：{e}")
                else:
                    print("上一筆告警間隔小於一分鐘")

                # 删除超出时间窗口（五分钟）的记录
                trigger_times = [t for t in trigger_times if t >= now - trigger_window]

                # 检查触发次数是否达到限制
                if len(trigger_times) >= trigger_limit:

                    file_path = r'D:\ai_team\APRON_image_process\email_record.txt'    
                    
                    # 检查文件是否存在
                    if not os.path.isfile(file_path):
                        # 如果文件不存在，创建一个空文件
                        with open(file_path, 'w') as file:
                            pass  # 创建空文件
                    
                    # 尝试读取文件内容
                    with open(file_path, 'r') as file:
                        lines = file.readlines()
                        if not lines:
                            ## 如果文件为空，直接寄信
                            
                            alarm_pic_images = {}

                            for i, dt in enumerate(trigger_times, 1):
                                formatted_time = dt.strftime("%Y%m%d_%H%M%S_%f")
                                alarm_pic_images[f"alarm_pic_image{i}"] = formatted_time

                            send_email_with_heathy_index(email_list, alarm_pic_images)

                            # 重置时间列表
                            trigger_times = []

                            # 將時間附加到檔案中
                            with open(file_path, 'a') as file:
                                formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
                                file.write(f"{formatted_time}\n")
                                
                            print("文件为空，寄出第一封告警信件。")
                        else:
                            last_email_time = lines[-1].strip()
                            print(f"上次发送邮件的时间是: {last_email_time}")
        
                            # 将字符串转换为 datetime 对象
                            last_email_time = datetime.strptime(last_email_time, "%Y-%m-%d %H:%M:%S")
                            previous_hour = last_email_time + timedelta(hours=4)  ## 要用加的
                        
                            # 计算上次寄信是否大於四小時
                            if now > previous_hour:
                                
                                alarm_pic_images = {}

                                for i, dt in enumerate(trigger_times, 1):
                                    formatted_time = dt.strftime("%Y%m%d_%H%M%S_%f")
                                    alarm_pic_images[f"alarm_pic_image{i}"] = formatted_time

                                send_email_with_heathy_index(email_list, alarm_pic_images)

                                # 重置时间列表
                                trigger_times = []

                                # 將時間附加到檔案中
                                with open(file_path, 'a') as file:
                                    formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
                                    file.write(f"{formatted_time}\n")

                                print("=== 成功寄送一封APRON粉床厚度異常告警信件 ===")
                
                            else:
                                print("=== 每四小時限制寄送一封APRON粉床厚度異常告警信件 ===")

            else:
                cv2.putText(BGR_frame, 'normal', text_position_alarm, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_green, thickness=2)
                cv2.rectangle(BGR_frame, top_left_corner, bottom_right_corner, rectangle_color_green, thickness)
                cv2.putText(BGR_frame, 'start recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_green, thickness=2)

            

            # 每五分鐘儲存一次可辨識的圖片
            if (now - last_save_time) >= timedelta(minutes=5):
                timestamp_str = now.strftime("%Y%m%d_%H%M%S")
                filename = os.path.join(output_dir, f"{timestamp_str}.jpg")
                cv2.imwrite(filename, origin_frame)
                last_save_time = now


        else:
            # 畫整個影像的橘色框
            cv2.rectangle(BGR_frame, top_left_corner, bottom_right_corner, rectangle_color_orange, thickness)
            cv2.putText(BGR_frame, 'stop recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color_orange, thickness=2)
            print(f"料桿尚未達指定位置 , SSIM Score (BGR): {ssim_mean:.4f}")


        # 显示原始帧
        cv2.imshow('Original RTSP Stream', origin_frame)
        # 显示帧
        cv2.imshow('Recognition RTSP Stream', BGR_frame)

        # # ======這裡寫入影片檔======
        # out.write(BGR_frame)


        # 按下 'q' 键退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break


    # 释放 video capture 并关闭所有 OpenCV 窗口
    cap.release()
    # out.release()
    cv2.destroyAllWindows()