# -*- coding: utf-8 -*-
"""
Created on Tue Jun 17 11:18:26 2025

@author: ziyi.liu
"""

import cv2

def select_roi(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        param['start'] = (x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        param['end'] = (x, y)
        cv2.rectangle(param['image'], param['start'], param['end'], (255, 0, 0), 2)
        cv2.imshow('Select ROI', param['image'])

cap = cv2.VideoCapture('192.168.135.200_06_2025060515153410.mp4')
ret, frame = cap.read()  # 讀取一幀圖像來選擇ROI

roi_param = {'start': (0, 0), 'end': (0, 0), 'image': frame.copy()}
cv2.namedWindow('Select ROI')
cv2.setMouseCallback('Select ROI', select_roi, roi_param)

cv2.imshow('Select ROI', frame)
cv2.waitKey(0)
cap.release()
cv2.destroyAllWindows()

# 使用選擇的區域
x1, y1 = roi_param['start']
x2, y2 = roi_param['end']

# 計算四個角點
top_left = (x1, y1)
top_right = (x2, y1)
bottom_right = (x2, y2)
bottom_left = (x1, y2)

# 輸出座標
print("選擇的區域座標:")
print(f"左上角: {top_left}")
print(f"右上角: {top_right}")
print(f"右下角: {bottom_right}")
print(f"左下角: {bottom_left}")