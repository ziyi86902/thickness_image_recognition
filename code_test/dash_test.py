# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 10:36:21 2025

@author: ziyi.liu
"""
import os
import dash
from dash import html, dcc, Input, Output, State
import datetime
import base64
import zipfile
import io

# 圖片資料夾路徑
IMAGE_FOLDER = 'C:/Users/ziyi.liu/OneDrive - 李長榮集團/桌面/hz_plant-粉床厚度影像辨識/alarm_pic/'

def get_image_files():
    return sorted([f for f in os.listdir(IMAGE_FOLDER) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])

def filename_to_datetime(filename):
    try:
        base_name = os.path.splitext(filename)[0]
        return datetime.datetime.strptime(base_name, '%Y%m%d_%H%M%S_%f')
    except Exception:
        return None

app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "惠州廠APRON粉床厚度影像辨識系統"

# 預設的條件用戶名和密碼
VALID_USERNAME_PASSWORD_PAIRS = {
    'lcyh': 'lcyhai'
}

# 登錄頁面
login_layout = html.Div([
    html.H2("登入系統"),
    dcc.Input(id='username', type='text', placeholder='用戶名'),
    dcc.Input(id='password', type='password', placeholder='密碼'),
    html.Button('登入', id='login-button', n_clicks=0),
    html.Div(id='login-output', style={'color': 'red'})
])

# 主應用頁面
main_layout = html.Div([
    html.Div([
        html.H1("惠州廠 APRON 粉床厚度影像辨識系統", style={'color': 'white', 'textAlign': 'center', 'padding': '10px 0'})
    ], style={'backgroundColor': 'blue', 'marginBottom': '20px'}),

    dcc.ConfirmDialog(
        id='alert-dialog',
        message='有錯誤發生！'
    ),

    html.H2("搜尋指定時間範圍內的告警圖片"),
    html.Div([
        html.Label("開始時間：", style={'marginRight': '10px'}),
        dcc.DatePickerSingle(id='start-date', placeholder='選擇日期'),
        dcc.Dropdown(id='start-hour', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(24)], placeholder='小時', style={'width': '70px'}),
        dcc.Dropdown(id='start-minute', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(60)], placeholder='分鐘', style={'width': '70px'}),
        dcc.Dropdown(id='start-second', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(60)], placeholder='秒', style={'width': '70px'})
    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '10px'}),

    html.Div([
        html.Label("結束時間：", style={'marginRight': '10px'}),
        dcc.DatePickerSingle(id='end-date', placeholder='選擇日期'),
        dcc.Dropdown(id='end-hour', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(24)], placeholder='小時', style={'width': '70px'}),
        dcc.Dropdown(id='end-minute', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(60)], placeholder='分鐘', style={'width': '70px'}),
        dcc.Dropdown(id='end-second', options=[{'label': str(i).zfill(2), 'value': str(i).zfill(2)} for i in range(60)], placeholder='秒', style={'width': '70px'})
    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '10px'}),

    html.Button('搜尋圖片', id='search-button', n_clicks=0),
    html.Div(html.Button('下載所有圖片', id='download-button', n_clicks=0), id='download-button-container', style={'display': 'none'}),
    dcc.Download(id="download-zip"),

    html.Hr(),
    html.Div(id='image-gallery')
])

app.layout = html.Div([
    dcc.Store(id='login-status', data={'logged_in': False}),
    html.Div(id='page-content', children=login_layout),  # 正確指定初始顯示的佈局
])

@app.callback(
    [Output('page-content', 'children'),
    Output('login-status', 'data')],
    Input('login-button', 'n_clicks'),
    State('username', 'value'),
    State('password', 'value'),
    State('login-status', 'data')
)
def login(n_clicks, username, password, login_status):
    if login_status['logged_in']:
        return main_layout, login_status

    if n_clicks > 0:
        if username in VALID_USERNAME_PASSWORD_PAIRS and VALID_USERNAME_PASSWORD_PAIRS[username] == password:
            login_status['logged_in'] = True
            return main_layout, login_status
        else:
            return login_layout, {'logged_in': False, 'login_message': '用戶名或密碼錯誤'}

    return login_layout, login_status

@app.callback(
    Output('login-output', 'children'),
    Input('login-status', 'data')
)
def display_login_message(login_status):
    if not login_status['logged_in'] and 'login_message' in login_status:
        return login_status['login_message']
    return ''

@app.callback(
    [Output('start-hour', 'value'), Output('start-minute', 'value'), Output('start-second', 'value')],
    Input('start-date', 'date')
)
def reset_start_time(date):
    if date is not None:
        return '00', '00', '00'
    return None, None, None

@app.callback(
    [Output('end-hour', 'value'), Output('end-minute', 'value'), Output('end-second', 'value')],
    Input('end-date', 'date')
)
def reset_end_time(date):
    if date is not None:
        return '00', '00', '00'
    return None, None, None

@app.callback(
    [Output('alert-dialog', 'displayed'),
    Output('alert-dialog', 'message'),
    Output('image-gallery', 'children'),
    Output('download-button-container', 'style')],
    Input('search-button', 'n_clicks'),
    State('start-date', 'date'),
    State('start-hour', 'value'),
    State('start-minute', 'value'),
    State('start-second', 'value'),
    State('end-date', 'date'),
    State('end-hour', 'value'),
    State('end-minute', 'value'),
    State('end-second', 'value')
)
def update_gallery(n_clicks, start_date, start_hour, start_minute, start_second, end_date, end_hour, end_minute, end_second):
    if n_clicks > 0:
        if not (start_date and start_hour and start_minute and start_second and end_date and end_hour and end_minute and end_second):
            return True, "⚠️ 請完整輸入開始與結束時間", None, {'display': 'none'}
        try:
            start_time = f"{start_hour}:{start_minute}:{start_second}"
            end_time = f"{end_hour}:{end_minute}:{end_second}"
            start_dt = datetime.datetime.fromisoformat(start_date + 'T' + start_time)
            end_dt = datetime.datetime.fromisoformat(end_date + 'T' + end_time)
        except Exception as e:
            return True, f"⛔ 時間格式錯誤：{e}", None, {'display': 'none'}
        image_elements = []
        has_results = False
        for filename in get_image_files():
            dt = filename_to_datetime(filename)
            if dt and start_dt <= dt <= end_dt:
                has_results = True
                full_path = os.path.join(IMAGE_FOLDER, filename)
                with open(full_path, 'rb') as f:
                    encoded = base64.b64encode(f.read()).decode('utf-8')
                    image_elements.append(html.Div([
                        html.P(filename),
                        html.Img(src=f'data:image/jpeg;base64,{encoded}', style={'maxWidth': '400px'})
                    ], style={'margin': '10px'}))
        if not has_results:
            return True, "🔍 沒有找到符合時間範圍的圖片", None, {'display': 'none'}
        return False, "", html.Div(image_elements, style={'display': 'flex', 'flexWrap': 'wrap'}), {'display': 'block'}
    return False, "", html.Div([], style={'display': 'flex', 'flexWrap': 'wrap'}), {'display': 'none'}

@app.callback(
    Output("download-zip", "data"),
    Input("download-button", "n_clicks"),
    State('start-date', 'date'),
    State('start-hour', 'value'),
    State('start-minute', 'value'),
    State('start-second', 'value'),
    State('end-date', 'date'),
    State('end-hour', 'value'),
    State('end-minute', 'value'),
    State('end-second', 'value'),
    prevent_initial_call=True
)
def generate_zip(n_clicks, start_date, start_hour, start_minute, start_second, end_date, end_hour, end_minute, end_second):
    if n_clicks:
        start_time = f"{start_hour}:{start_minute}:{start_second}"
        end_time = f"{end_hour}:{end_minute}:{end_second}"
        start_dt = datetime.datetime.fromisoformat(start_date + 'T' + start_time)
        end_dt = datetime.datetime.fromisoformat(end_date + 'T' + end_time)
        memory_file = io.BytesIO()
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for filename in get_image_files():
                dt = filename_to_datetime(filename)
                if dt and start_dt <= dt <= end_dt:
                    full_path = os.path.join(IMAGE_FOLDER, filename)
                    zf.write(full_path, os.path.basename(full_path))
        memory_file.seek(0)
        return dcc.send_bytes(memory_file.getvalue(), filename="images.zip")
    return dash.no_update

if __name__ == '__main__':
    app.run(debug=True)
    # app.run(debug=True, host='0.0.0.0', port=8050)