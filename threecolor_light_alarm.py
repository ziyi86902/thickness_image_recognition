import pandas as pd
import os
import configparser
from datetime import datetime, timedelta
from osisoft.pidevclub.piwebapi import pi_web_api_client
from osisoft.pidevclub.piwebapi.models import PITimedValue
import requests
import urllib3
# 關閉未驗證 HTTPS 請求的警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
# 發送 request 時不驗證憑證（verify=False）
response = requests.get("https://hpi.lcygroup.com", verify=False)

def write_back_to_PI_system(current_health_index, tagname, username, password):
    client = pi_web_api_client.PIWebApiClient(f"https://hpi.lcygroup.com/piwebapi", useKerberos=False, verifySsl=False, username=username,password=password)
    if pd.notnull(current_health_index):
        predict = client.point.get_by_path(f"\\\\LCYPIh_DA\\" + tagname).web_id  ## tagID
        value = PITimedValue()
        value.value = current_health_index
        value.timestamp = str(now)
        try:
            _ = client.stream.update_value(predict, value)
            print("    Writing Successful")
        except:
            print("    Writing Fail")


# 三色燈告警判斷 0 : 正常，1 : 異常
if __name__ == '__main__':

    # 创建 ConfigParser 对象
    config = configparser.ConfigParser()

    with open('config.ini', encoding='utf-8') as config_file:
        config.read_file(config_file)

    username = config.get('Settings', 'username')
    password = config.get('Settings', 'password')


    # 取得當前時間
    now = datetime.now()   

    file_path = r'D:\ai_team\APRON_image_process\email_record.txt'
    file_path_alarm = r'D:\ai_team\APRON_image_process\email_record_alarm.txt'    

    # 检查文件是否存在
    if not os.path.isfile(file_path):
        print("找不到寄信紀錄，輸出0至PI點位")
        write_back_to_PI_system(0, "APRON_thickness", username, password)
    else:
        with open(file_path, 'r') as file:
            lines = file.readlines()
            last_email_time = lines[-1].strip()
    
            # 将字符串转换为 datetime 对象
            last_email_time = datetime.strptime(last_email_time, "%Y-%m-%d %H:%M:%S")
            previous_hour = last_email_time + timedelta(hours=4)  ## 要用加的
    
            # 计算上次告警是否大於四小時
            if now > previous_hour:

                # 检查文件是否存在
                if not os.path.isfile(file_path_alarm):
                    # 如果文件不存在，创建一个空文件
                    with open(file_path_alarm, 'w') as file:
                        pass  # 创建空文件

                    # 尝试读取文件内容
                    with open(file_path_alarm, 'r') as file:
                        lines = file.readlines()
                        if not lines:
                            # 將時間附加到檔案中
                            with open(file_path_alarm, 'a') as file:
                                formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
                                file.write(f"{formatted_time}\n")
                            print("符合告警條件，三色燈告警一次")
                            write_back_to_PI_system(1, "APRON_thickness", username, password)
                        else:
                            last_email_time = lines[-1].strip()    
                            # 将字符串转换为 datetime 对象
                            last_email_time = datetime.strptime(last_email_time, "%Y-%m-%d %H:%M:%S")
                            previous_hour = last_email_time + timedelta(hours=4)  ## 要用加的
                        
                            # 计算上次寄信是否大於四小時
                            if now > previous_hour:
                                print("符合告警條件，三色燈告警一次")
                                write_back_to_PI_system(1, "APRON_thickness", username, password)
                            else:
                                print("符合告警條件，但三色燈最多四小時告警一次")
                                write_back_to_PI_system(0, "APRON_thickness", username, password)
                else:
                    # 尝试读取文件内容
                    with open(file_path_alarm, 'r') as file:
                        lines = file.readlines()
                        if not lines:
                            # 將時間附加到檔案中
                            with open(file_path_alarm, 'a') as file:
                                formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
                                file.write(f"{formatted_time}\n")
                            print("符合告警條件，三色燈告警一次")
                            write_back_to_PI_system(1, "APRON_thickness", username, password)
                        else:
                            last_email_time = lines[-1].strip()    
                            # 将字符串转换为 datetime 对象
                            last_email_time = datetime.strptime(last_email_time, "%Y-%m-%d %H:%M:%S")
                            previous_hour = last_email_time + timedelta(hours=4)  ## 要用加的
                        
                            # 计算上次寄信是否大於四小時
                            if now > previous_hour:
                                print("符合告警條件，三色燈告警一次")
                                write_back_to_PI_system(1, "APRON_thickness", username, password)
                            else:
                                print("符合告警條件，但三色燈最多四小時告警一次")
                                write_back_to_PI_system(0, "APRON_thickness", username, password)
            else:
                print("不符合告警條件")
                write_back_to_PI_system(0, "APRON_thickness", username, password)

