# 粉床厚度影像辨識系統

此專案使用 RTSP 流從攝像頭獲取影像，利用 SSIM 衡量相似性並監測影像中的關鍵區域。系統在檢測到特定條件時會觸發警報並發送電子郵件通知。

## 概述
該系統主要用于監控粉床厚度，並在發現異常時通知相關人員。通過分析攝影機的連續影像，該系統能夠鑑別影像中指定區域的變化並在觸發條件下發送電子郵件。

## 功能說明
1. **影像相似性檢測**：
    - 使用 `skimage.metrics` 中的 SSIM 來衡量影像的相似性，確保目标區域的影像穩定。
2. **區域處理與分析**：
    - 對指定區域進行影像處理、二值化，和噪點清除。基於閾值檢測區域內異常變化。
3. **警報觸發**：
    - 在特定時間窗內檢測到多次異常，系統自動對相關人员發出警報通知。
4. **異常告警**：
    - 當影像斷線或指定區域發生異常時，系統將通過電子郵件通知相關人員。
5. **備份与存檔**：
    - 異常影像將被備份並存儲於 NAS。

## 程式碼結構
- `calculate_ssim(imageA, imageB)`: 計算影像的 SSIM 以測量相似性。

- `check_start(frame, image, points)`: 檢測目標區域使用 SSIM 進行相似度比較。

- `process_region(frame, x, y, w, h, threshold_value, min_area_threshold_white, min_area_threshold_black)`: 處理影像的特定區域，進行影像處理和噪音消除。

- `send_email_with_heathy_index(email_list, alarm_pic_images)`: 發送包含異常影像的電子郵件警告。

- `send_email_with_disconnected(email_list)`: 發送攝影機連接失敗的警告電子郵件。

- **主程式區**： 
  設定 RTSP 流來源，持續檢測影像，存檔影像并定期檢測系统的健康狀況。

- **配置文件**： 
  確保提供 `config.ini`，其中包含需要的電子郵件設置。

## 使用方法
- 配置 RTSP 流和其他必要資源。
- 執行主程式(使用CMD啟動程式上線)：
  ```bash
  python main.py
  ```
- 三色燈告警程式包成threecolor_light_alarm.bat使用wondows排程部署
- 主機 : 192.168.129.17，環境 : apron_image_process (conda activate apron_image_process)


## 問題排查
- **無法連接攝像機**：
  - 檢查 RTSP 流地址和網絡連接。
- **電子郵件未發送**：
  - 驗證 SMTP 配置和網絡連接。
- **影像處理性能**：
  - 調整門檻值，並確保足夠的硬體性能以處理影像流。

