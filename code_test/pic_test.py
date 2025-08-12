import cv2
import numpy as np
import os
from skimage.metrics import structural_similarity as ssim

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


    # # 根据给定条件修改 final_binary_roi 中的值
    # for row in range(final_binary_roi.shape[0]):
    #     for col in range(final_binary_roi.shape[1]):
    #         # 示例条件：如果在指定的第1到第X列范围内，并且当前像素是白色
    #         if row < x_cols and final_binary_roi[row, col] == 255:
    #             final_binary_roi[row, col] = 0  # 将白色变成黑色（例如）

    # # 打印 ROI 内的值，保留矩阵的形状，并添加行索引
    # print("ROI 中的值:")
    # for idx, row in enumerate(final_binary_roi):
    #     print(f"Row {idx}: " + ' '.join(map(str, row)))

    # 计算白色面积
    white_area = cv2.countNonZero(final_binary_roi)
    # 将处理后的结果转回BGR后放回原始帧中
    frame[y:y+h, x:x+w] = cv2.cvtColor(final_binary_roi, cv2.COLOR_GRAY2BGR)

    return white_area

def process_next_image():
    global current_index
    if current_index < len(images_list):
        image_path = images_list[current_index]
        process_image(image_path)
        current_index += 1
    else:
        print("所有圖像已處理完畢.")

def process_image(image_path):
    BGR_frame = cv2.imread(image_path)
    origin_frame = BGR_frame.copy()
    points = np.array([[0, 400], [300, 350], [1125, 450], [1000, 720], [0, 720]])
    ssim_mean = check_start(BGR_frame, reference_image, points)
    
    height, width = BGR_frame.shape[:2]
    thickness = 5
    text_position = (20, 50)  # 定义文本位置，在图像左上角偏移
    text_position = (1000, 80)  # 定义文本位置，在图像右上角的偏移
    text_position_alarm = (1000, 110)  # 定义文本位置，在图像右上角的偏移

    threshold_value = 165   # 170
    white_area_1 = process_region(BGR_frame, 441, 414, 10, 100, threshold_value, 130, 90)
    white_area_2 = process_region(BGR_frame, 511, 424, 7, 100, threshold_value, 75, 45)

    if ssim_mean >= 0.284:
        if white_area_1 <= 200 and white_area_2 <= 145:
            rectangle_color = (0, 0, 255)
            cv2.rectangle(BGR_frame, (0,0), (width, height), rectangle_color, thickness)
            cv2.putText(BGR_frame, 'start recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color, thickness=2)
            cv2.putText(BGR_frame, 'Abnormal', text_position_alarm, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color, thickness=2)
            text = 'Abnormal'
        else:
            rectangle_color = (0, 255, 0)
            cv2.rectangle(BGR_frame, (0,0), (width, height), rectangle_color, thickness)
            cv2.putText(BGR_frame, 'start recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color, thickness=2)
            cv2.putText(BGR_frame, 'Normal', text_position_alarm, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color, thickness=2)
            text = 'Normal'


    else:
        rectangle_color = (0, 165, 255)
        cv2.rectangle(BGR_frame, (0,0), (width, height), rectangle_color, thickness)
        cv2.putText(BGR_frame, 'stop recognize', text_position, cv2.FONT_HERSHEY_SIMPLEX, fontScale=1, color=rectangle_color, thickness=2)
        text = '稈未到位'

    print(f"Processed : {image_path}: SSIM : {ssim_mean:.4f}, 第一根桿子白色面积 ：{white_area_1}, 第二根桿子白色面积 ：{white_area_2}, 目前粉床狀態 : {text}")
    cv2.imshow('test recognition Image', BGR_frame)
    cv2.imshow('test original Image', origin_frame)

    # 將圖片儲存為 JPG 檔案
    file_path = 'processed_image.jpg'
    cv2.imwrite(file_path, BGR_frame)
    file_path = 'processed_image_origin.jpg'
    cv2.imwrite(file_path, origin_frame)


if __name__ == '__main__':
    # 初始化圖像清單和索引
    image_folder = 'D:/ai_team/ziyi_test/pic/'
    images_list = [os.path.join(image_folder, f) for f in os.listdir(image_folder) if f.endswith('.jpg')]
    current_index = 0

    # 加載參考圖像
    reference_image = cv2.imread('D:/ai_team/ziyi_test/sample.jpg', cv2.IMREAD_GRAYSCALE)

    process_next_image()

    while True:
        key = cv2.waitKey(0)  # 增加延迟
        if key == ord('q'):
            break
        elif key == ord('d'):  # 下一张
            if current_index < len(images_list) - 1:
                current_index += 1
                process_image(images_list[current_index])
            else:
                print("已是最后一张图像。")
        elif key == ord('a'):  # 上一张
            if current_index > 0:
                current_index -= 1
                process_image(images_list[current_index])
            else:
                print("已是第一张图像。")

    cv2.destroyAllWindows()