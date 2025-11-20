import pigpio
import time
from enum import Enum
import threading as t
import re
import bluetooth
from Bluetooth.bluetooth_communication import BluetoothHandler
import cv2
import numpy as np
import struct
import json
import ast
import os

from Config_Color import user_color_ranges
from Config_Position import position
from Config_Servo import calibration_data

bt = BluetoothHandler()

# 初始化攝像頭
cap = cv2.VideoCapture(0)

class Servo_Position(Enum):
    U_Outside = 0
    U_Inside  = 1
    D_Outside = 2
    D_Inside  = 3
    L_Outside = 4
    L_Inside  = 5
    R_Outside = 6
    R_Inside  = 7

class Servo_Angle(Enum):
    U_Outside_Middle = 140#特別
    U_Outside_Go = 10  # 0有點緊 origin 5
    U_Outside_Back = 180

    D_Outside_Middle = 145
    D_Outside_Go = 50 #55有點緊?
    D_Outside_Back = 180

    L_Outside_Middle = 100
    L_Outside_Go = 0
    L_Outside_Back = 180

    R_Outside_Middle = 130
    R_Outside_Go = 0
    R_Outside_Back = 180

    U_Inside_CW = 0
    U_Inside_Middle = 90
    U_Inside_CCW = 180

    D_Insdie_CW = 0
    D_Inside_Middle = 90
    D_Insdie_CCW = 180

    R_Inside_CW = 0
    R_Inside_Middle = 85
    R_Inside_CCW = 180

    L_Inside_CW = 0
    L_Inside_Middle = 90
    L_Inside_CCW = 180

'''
# 定義顏色範圍
color_ranges={
    'R':([0,100,100],[5,255,255]),
    'Y':([30,100,100],[35,255,255]),
    'B':([105,100,100],[115,255,255]),
    'G':([60,100,100],[70,255,255]),
    'O':([7,100,100],[14,255,255]),
    'W':([0,0,100],[360,25,255])
}
'''


# 檢測區域的主要顏色
def detect_color(hsv_roi):
    color_detected = "unknown"
    max_area = 0
    for color, (lower, upper) in user_color_ranges.items():
        mask = cv2.inRange(hsv_roi, np.array(lower), np.array(upper))
        area = cv2.countNonZero(mask)
        if area > max_area:
            max_area = area
            color_detected = color
    return color_detected
Count = 0
Color_Array =[[None for _ in range(9)]for _ in range(6)]
def DetectColor():
    global Count
    # 讓用戶輸入左上和右下的座標
    #x1, y1 = map(int, input("請輸入左上角座標 (x1 y1)：").split())
    #x2, y2 = map(int, input("請輸入右下角座標 (x2 y2)：").split())
    x1, y1 = 61,38
    x2, y2 = 724,683
    def Detect():
        ret, frame = cap.read()  # 從攝像頭讀取影像
        #if not ret:
        #    break

        # 只對選定的ROI進行處理
        roi = frame[y1:y2, x1:x2]  # 根據輸入的座標取得ROI區域
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)  # 將ROI轉換為HSV顏色空間

        # 計算每個區塊的寬和高 (3x3)
        block_width = (x2 - x1) // 3
        block_height = (y2 - y1) // 3
        
        # 用來存儲9個區塊的顏色
        colors_in_blocks = []

        # 分成3x3的網格並檢測顏色
        for row in range(3):
            for col in range(3):
                # 計算每個區塊的左上角和右下角座標
                x_start = col * block_width
                y_start = row * block_height
                x_end = (col + 1) * block_width
                y_end = (row + 1) * block_height
                
                # 提取該區域的影像
                block = roi[y_start:y_end, x_start:x_end]
                hsv_block = hsv[y_start:y_end, x_start:x_end]
                
                # 檢測該區塊的主要顏色
                block_color = detect_color(hsv_block)
                colors_in_blocks.append(block_color)
                
                # 在影像上畫出該區塊的邊界和顏色標籤
                cv2.rectangle(roi, (x_start, y_start), (x_end, y_end), (255, 255, 255), 2)
                cv2.putText(roi, block_color, (x_start + 10, y_start + 30), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # 顯示帶有3x3區塊和顏色標籤的ROI
        #cv2.imshow('ROI', roi)  
        
        # 如果需要，可以輸出每個區塊的顏色（例如，從1到9）
        for i, color in enumerate(colors_in_blocks):
            Color_Array[Count][i] = color
            print(f"{Count}: 區塊 {i + 1}: {color}")
        
        #if cv2.waitKey(1) & 0xFF == ord('q'):  # 按下 'q' 退出
        #    break

    
    #cv2.destroyAllWindows()
    # 主循環
    #while True:
    Detect()
    #cap.release()
    Count = Count + 1

'''
 x_1 : outside
 x_2 : inside
'''
pi = pigpio.pi()
# U D L R 、Out/in
servo_pins = [24, 23, 5, 6, 13, 19, 17, 4]

# 自定义每个伺服马达的校准脉宽范围
'''
calibration_data = {
    23: {"min_pulse_width": 500, "max_pulse_width": 2400},
    6: {"min_pulse_width": 600, "max_pulse_width": 2150},
    19: {"min_pulse_width": 500, "max_pulse_width": 2225},
    4: {"min_pulse_width": 630, "max_pulse_width": 2275},
    # 24上:極限1200
    24: {"min_pulse_width": 1250, "max_pulse_width": 2500},
    5: {"min_pulse_width": 500, "max_pulse_width": 2500},
    13: {"min_pulse_width": 625, "max_pulse_width": 2000},
    17: {"min_pulse_width": 1100, "max_pulse_width": 2200},
    
}
'''


current_angles = {pin: None for pin in servo_pins}

def set_servo_angle(pi, gpio_pin, angle, check_current=True,NoDelay = False):
    global current_angles

    # 如果不需要检查当前角度，直接移动
    if not check_current or current_angles[gpio_pin] != angle:
        # 限制角度在 0° 到 180° 之间
        angle = max(0, min(180, angle))

        # 读取每个伺服马达的校准脉宽范围
        min_pulse_width = calibration_data[gpio_pin]["min"]
        max_pulse_width = calibration_data[gpio_pin]["max"]

        # 计算对应的脉宽
        pulse_width = min_pulse_width + (angle / 180.0) * (max_pulse_width - min_pulse_width)

        # 设置伺服的 PWM 脉宽
        pi.set_servo_pulsewidth(gpio_pin, pulse_width)

        # 更新当前角度
        current_angles[gpio_pin] = angle
        #print(str(gpio_pin) + "'s angle:" + str(current_angles[gpio_pin]))
        print(f"{gpio_pin} 移動到角度 {angle}°, 脈寬: {pulse_width}µs")
        if(NoDelay == False):
            time.sleep(0.5)
    else:
        print(f"{gpio_pin} 省略了一次動作,角度{angle}°、脈寬: µs")

def Turn_Right(n,d):
    right_i_degree_out = 180
    right_i_degree_in = 0
    
    if(d == -1):
        right_i_degree_out = 0
        right_i_degree_in = 180
        
    if(n == 2):
        set_servo_angle(pi, servo_pins[6], 180)
        set_servo_angle(pi, servo_pins[7], right_i_degree_in)
        set_servo_angle(pi, servo_pins[6], 0)
        
    set_servo_angle(pi, servo_pins[7], right_i_degree_out,True,True)
    time.sleep(0.4)
    if(n == 2):
        time.sleep(0.4)
    R_W()
    time.sleep(0.2)
        
def Turn_Left(n,d):
    left_i_degree_out = 180
    left_i_degree_in = 0
    
    
    if(d == -1):
        left_i_degree_out = 0
        left_i_degree_in = 180
        
    if(n == 2):
        set_servo_angle(pi, servo_pins[4], 180)
        set_servo_angle(pi, servo_pins[5], left_i_degree_in)
        set_servo_angle(pi, servo_pins[4], 10)
    
    set_servo_angle(pi, servo_pins[5], left_i_degree_out,True,True)
    time.sleep(0.4)
    if(n == 2):
        time.sleep(0.4)
    L_W()
    
def Turn_Down(n,d):
    down_i_degree_out = 180
    down_i_degree_middle = 90
    down_i_degree_in = 0
    
    if(d == -1):
        down_i_degree_out = 0
        down_i_degree_in = 180
        
    if(n == 2):
        set_servo_angle(pi, servo_pins[2], 180)
        set_servo_angle(pi, servo_pins[3], down_i_degree_in)
        set_servo_angle(pi, servo_pins[2], Servo_Angle.D_Outside_Go.value)
        
    #L_R_Go()
    
    set_servo_angle(pi, servo_pins[3], down_i_degree_out)
    time.sleep(0.2)
    D_W()
 
def Turn_Top(n , d):
    d1 = 0
    d2 = 180
    set_servo_angle(pi, servo_pins[0], 20)
    if(d == -1):
        d1 = 180
        d2 = 0
        
    if(n == 2):
        set_servo_angle(pi, servo_pins[0], 180)
        set_servo_angle(pi, servo_pins[1], d1)
        set_servo_angle(pi, servo_pins[0], 0)
    
    set_servo_angle(pi, servo_pins[1], d2)
    time.sleep(0.5)
    U_W()
  
def Turn_Back(n , d):
    L_R_Back()
    set_servo_angle(pi, servo_pins[1], 180,True,True)
    set_servo_angle(pi, servo_pins[3], 0,True,True)
    
    time.sleep(0.5)
    L_R_Go()
    U_D_W()
    
    Turn_Right(n,d)
    
    set_servo_angle(pi, servo_pins[0], 180,True,True)
    #time.sleep(0.5)
    L_R_Back()
    
    set_servo_angle(pi, servo_pins[1], 0,True,True)
    set_servo_angle(pi, servo_pins[3], 180,True,True)
    
    time.sleep(0.15)
    L_R_Go()
    
    U_D_W()
        
def Turn_Front(n , d):
    # let outside Back
    
    L_R_Back()
    set_servo_angle(pi, servo_pins[1], 180,True,True)
    #time.sleep(0.1)
    set_servo_angle(pi, servo_pins[3], 0,True,True)

    time.sleep(0.5)
    L_R_Go()
    U_D_W()
    
    Turn_Left(n,d)
    time.sleep(0.1)

    
    set_servo_angle(pi, servo_pins[0], 0,True,True)
    L_R_Back()

    #time.sleep(0.2)
    set_servo_angle(pi, servo_pins[1], 0,True,True)
    #time.sleep(0.07)
    set_servo_angle(pi, servo_pins[3], 180,True,True)
   
    time.sleep(0.15)
    L_R_Go()
    #time.sleep(0.2)
    U_D_W()
        
def Decode_String(txt):
    array = txt.split(' ')
    num = len(array)
    print(array,", Count:",num)
    print("view:")
    for i in array:
        Search(i)
    bt.send("end\n\0")
    
def Search(txt):
    n = 1
    numbers = re.findall(r'\d+',txt)
    if(numbers):
        n = list(map(int,numbers))[0]
    if('R' in txt):
        d = 1
        if("'" in txt):
            d = -1
        Turn_Right(n,d)
        print(txt,"d=",d,"n=",n)
    elif('D' in txt):
        d = 1
        if("'" in txt):
            d = d * -1
        Turn_Down(n,d)
        print(txt,"d=",d,"n=",n)
    elif('L' in txt):
        d = 1
        if("'" in txt):
            d = d * -1
        Turn_Left(n,d)
        print(txt,"d=",d,"n=",n)
    elif('U' in txt):
        d = 1
        if("'" in txt):
            d = -1
        Turn_Top(n,d)
        print(txt,"d=",d,"n=",n)
    elif('F' in txt):
        d = 1
        if("'" in txt):
            d = -1
        Turn_Front(n,d)
        print(txt,"d=",d,"n=",n)
    elif('B' in txt):
        d = 1
        if("'" in txt):
            d = -1
        Turn_Back(n,d)
        print(txt,"d=",d,"n=",n)
    bt.send("next\n\0")
    
def All_Motor_Init(x:bool):
    '''
    let the motor's inside turn to middle and let the motor's outside turn back
    param
        x:
            true  -> motor's outside go out
            false -> motor's outside just back
    '''

    def t1_1():
        # let all outside motor back
        All_Outside_Back()

    def t1_2():
        #let all inside motor turn to middle
        All_Inside_Middle()
    
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    
    # Asynchronous
    t11.start()
    t12.start()

    # wait all thread complete
    t11.join()
    t12.join()
     
    #let all outside motor to middle
    if(x == True):
        All_Outside_Go()
    #sendString(f'pi: All Motor Init(Upper:{x})')
    
def All_Outside_Back():
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)
    time.sleep(0.2)    

def All_Outside_Go():
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)
        
def All_Inside_Middle():
    for i in range(1,8,2):
        if(i==3):
            set_servo_angle(pi, servo_pins[i], Servo_Angle.D_Inside_Middle.value,True,True)
            time.sleep(0.1)
            continue
        if(i==7):
            set_servo_angle(pi, servo_pins[i],Servo_Angle.R_Inside_Middle.value,True,True)
            time.sleep(0.1)
            continue
        set_servo_angle(pi, servo_pins[i], 90,True,True)
        time.sleep(0.1)
    time.sleep(0.5)
    
def L_R_Middle():
    # let left and right 's inside turn to middle
    set_servo_angle(pi, servo_pins[Servo_Position.L_Inside.value], Servo_Angle.L_Inside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
    time.sleep(0.5)

def U_D_Middle():
    # let Top and down 's inside turn to middle
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value,True,True)
    time.sleep(0.5)
    
def L_R_Go():
    # let left and right 's outside Go
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)
    time.sleep(0.2)

def L_R_Back():
    # let left and right 's outside Back
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)

    for i in range(4,7,2):
        set_servo_angle(pi, servo_pins[i], 180,True,True)
        time.sleep(0.1)
    time.sleep(0.2)
    
def U_D_Go():
    # let top and down 's outside Go
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
    #time.sleep(0.2)

def U_D_Back():
    # let top and down 's outside Back
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    time.sleep(0.2)

def R_W():
    # let the Right side's servo init
    '''
    1. let the outside back half
    2. let the inside middle
    3. let the outside go
    '''
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value)
    time.sleep(0.1)
def L_W():
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Inside.value], Servo_Angle.L_Inside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value)
    time.sleep(0.1)
def U_W():
    #                                   150
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value)
    time.sleep(0.1)
def D_W():
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value)
    time.sleep(0.1)
    
def L_R_W():
    # let left and right sides' servo init in the same time
    # will wait them finish
    def t1_1():
        L_W()
    def t1_2():
        R_W()
            
    U_D_Go()
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    
    t11.start()
    t12.start()
    t11.join()
    t12.join()
    
def U_D_W():
    # let Up and down sides' servo init in the same time
    # will wait them finish
    def t1_1():
        U_W()
    def t1_2():
        D_W()
            
    L_R_Go()
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    
    t11.start()
    t12.start()
    t11.join()
    t12.join()   
    
def X(n:int,d = 1):
    '''
    param
    n=> 1:90 / 2:180
    d=> 1:正轉 / 2: 反轉
    '''
    rd1 = 0
    rd2 = 180
    ld1 = 180
    ld2 = 0

    if(d == -1):
        rd1 = 180
        rd2 = 0
        ld1 = 0
        ld2 = 180

    if(n ==2):
        U_D_Go()
        L_R_Back()
        set_servo_angle(pi, servo_pins[Servo_Position.L_Inside.value], ld1 , True ,True)
        set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], rd1 , True ,True)
        time.sleep(0.1)
        
    L_R_Go()
    time.sleep(0.4)
    U_D_Back()
        
    U_D_Middle()
    set_servo_angle(pi, servo_pins[Servo_Position.L_Inside.value], ld2 , True ,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], rd2,True,True)

    time.sleep(0.4)
    if(n == 2):
        time.sleep(0.5)
    #set_angle_inside(180, part_right_i)
    U_D_Go()
    time.sleep(0.5)
    L_R_W()
        
def Y(n,d=1):
    ud1 = 180
    ud2 = 0
    dd1 = 0
    dd2 = 180

    if(d == -1):
        ud1 = 0
        ud2 = 180
        dd1 = 180
        dd2 = 0
    
    if(n ==2):
        L_R_Go()
        U_D_Back()
        set_servo_angle(pi, servo_pins[Servo_Position.U_Inside.value], ud1 , True ,True)
        set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], dd1,True,True)
        time.sleep(0.3)
        
        
    U_D_Go()
    time.sleep(0.6)
    L_R_Back()
        
    L_R_Middle()
    set_servo_angle(pi, servo_pins[1], ud2 , True ,True)
    set_servo_angle(pi, servo_pins[3], dd2 , True ,True)

    time.sleep(0.2)
    if(n == 2):
        time.sleep(0.5)
    #set_angle_inside(180, part_right_i)
    L_R_Go()
    time.sleep(0.5)
    U_D_W()
    
def Wait():
    # wait the bluetooth's message 
    # ('OK')
    def t1_1():
        while(1):
            print("正在等待OK")
            status = bt.receive()
            title = status.split('\n')[0]
            print(title)
            if(str(title).upper()=="OK"):
                print("OK is True")
                t12.start()
                t12.join()
                break
        time.sleep(0.03)
    # 
    def t1_2():
        set_servo_angle(pi, servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value,True,True)
        set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
        set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
        set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
        set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)
        
    ''''
    1. let the up outside back
    2. let the up inside to cw
    3.4.5. let the right & left inside middle
    6. let the right outside back
    7. let the left outside middle
    8. let the down ousdie go
    '''
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_CW.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)        
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value],Servo_Angle.D_Inside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    #sendString("Put the Rubik's Cube on the robot!")
        
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    
    t11.start()
    t11.join()
    
def SendColor(ca):
    array =[[None for _ in range(9)]for _ in range(6)]
    # U R F D L B
    ca[4].reverse()
    ca[5].reverse()
    array[0] = ca[4]
    array[1] = ca[1]
    array[2] = ca[2]
    array[3] = ca[5]
    array[4] = ca[3]
    array[5] = ca[0]
    print(array)
    string = "".join(map(str,[num for row in array for num in row]))
    print(string)
    bt.send("Color"+"\n"+string+"\0")
    
'''
Angle instruction

[insdie]
0  -> CW
90 -> Middle
180-> CCW
     ----------------------------       
[outside]
0   -> Go
90  -> Middle
180 -> Back
'''      
def wait_color():
    L_R_Go()
    time.sleep(0.1)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    time.sleep(0.4)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Insdie_CW.value,True,True)
    time.sleep(0.4)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    time.sleep(0.5)
    L_R_Back()

def start_check_color():
    GetColor()
    time.sleep(0.2)
    for i in range(0,3,1):
        Y(1)
        time.sleep(0.3)
        GetColor()
        time.sleep(0.15)

    Y(-1)
    time.sleep(0.2)
    X(1)
    time.sleep(0.2)
    GetColor()
    time.sleep(0.2)
    X(2)
    time.sleep(0.2)
    GetColor()
    SendColor(Color_Array)
    time.sleep(0.2)
    #Y(2,1)
    X(1,1)
    
def GetColor():
    wait_color()
    time.sleep(0.1)
    DetectColor()
    L_R_Go()
    
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value ,True,True)
    time.sleep(0.2)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value ,True,True)
    time.sleep(0.2)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value ,True,True)
    time.sleep(0.2)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
    time.sleep(0.2)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)

def Test():
    set_servo_angle(pi,servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Middle.value,False,True)
    time.sleep(1)
    set_servo_angle(pi,servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Back.value,True,True)
    time.sleep(1)
    
def Test_Inside():
    # test all motor inside 
    # let 0 -> 90 -> 180 -> 90
    for i in range(1,8,2):
        set_servo_angle(pi, servo_pins[i], 0,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 90,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 180,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 90,True,True)
        time.sleep(0.5)

def Test_Outside():
    # test all motor outside 
    # let 0 -> 90 -> 180 -> 0
    for i in range(0,8,2):
        set_servo_angle(pi, servo_pins[i], 0,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 90,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 180,True,True)
        time.sleep(0.5)
        set_servo_angle(pi, servo_pins[i], 180,True,True)
        time.sleep(0.5)

def Color_Dectect_Motor():
    All_Outside_Go()
    time.sleep(1.5)
    L_R_Go()
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    time.sleep(0.4)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Insdie_CW.value,True,True)
    time.sleep(0.4)
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    time.sleep(0.5)
    L_R_Back()

def U_fixed():
    set_servo_angle(pi,servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Go.value)
    Pause_Servo()
    a = input()
    set_servo_angle(pi,servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Back.value)

def Pause_Servo():
     for pin in servo_pins:
        pi.set_servo_pulsewidth(pin, 0)
    
def Test1():
    All_Motor_Init(False)
    #set_servo_angle(pi,servo_pins[Servo_Position.L_Outside.value],Servo_Angle.Outside_Go.value)
    
def Test2():
    set_servo_angle(pi,servo_pins[Servo_Position.L_Outside.value],Servo_Angle.Outside_Go.value)
    set_servo_angle(pi,servo_pins[Servo_Position.D_Outside.value],0)

def Test_Inside_Servo(p:Servo_Position):
    for i in range(0,181,10):
        set_servo_angle(pi,servo_pins[p.value],i)

def Solve_Cube():
    Count = 0
    Color_Array =[[None for _ in range(9)]for _ in range(6)]
    All_Motor_Init(True)
    time.sleep(1)
    start_check_color()
    rec = bt.receive().split('\n')
    title = rec[0]
    print("title:"+title)
    if(title == "SolveStep"):
        solve = rec[1]
        print(solve)
    else:
        print("sloving's title error")

    if("Error" in solve):
        All_Motor_Init(0)
        print("Error")
    else:
        Decode_String(solve)

    All_Motor_Init(0)

def Color_Setting():
    #print("In Color Setting")
    str_temp = bt.receive().split('\n')
    #print("Origin Data = " + str(str_temp))
    json_part = str_temp[1].replace('\x00','')
    title_part = str_temp[0]
    #print("title_part:" + title_part)
    if(str(title_part) == "EndColorMode"):
        #print("already return")
        return
    # 解析內部 JSON
    data = json.loads(json_part)
    #print(data)
    first_key = next(iter(data))
    color = first_key.split("_")[0]
    lower = list(map(int, data[color+"_Lower"]))
    upper = list(map(int, data[color+"_Upper"]))
    first_key = first_key[0].upper()

    #print("Origin range:"+str(color_ranges[first_key]))
    user_color_ranges[first_key] = (lower, upper)
    #print("New range:"+ str(color_ranges[first_key]))
    

    config_path = "/home/sivs/Desktop/python_code/Cube Solver1/Config_Color.py"
    with open(os.path.abspath(config_path), "w", encoding="utf-8") as f:
        f.write("user_color_ranges = {\n")
        for color, (low, high) in user_color_ranges.items():
            f.write(f"    '{color}': ({low}, {high}),\n")
        f.write("}\n")

    #print("config.py 已更新完畢 ✅")

    with open(os.path.abspath(config_path), "r", encoding="utf-8") as f:
        print("📄 實際內容：")
        print(f.read())
    Color_Setting()

def SetMotorMode():
    stop_event = t.Event()
    def task1():
        All_Outside_Back()
        while not stop_event.is_set():
            str_temp = bt.receive().split('\n')
            json_part = str_temp[1].replace('\x00','')
            title_part = str_temp[0]
            
            # 解析內部 JSON
            data = json.loads(json_part)
            top = int(data["MotorTop"])
            Bottom = int(data["MotorBottom"])
            Left = int(data["MotorLeft"])
            Right = int(data["MotorRight"])
            
            set_servo_angle(pi,Servo_Position.U_Outside.value,top)
            set_servo_angle(pi,Servo_Position.D_Outside.value,Bottom)
            set_servo_angle(pi,Servo_Position.L_Outside.value,Left)
            set_servo_angle(pi,Servo_Position.R_Outside.value,Right)
    def task2():
        stop_event.is_set()
    
    config_path = "/home/sivs/Desktop/python_code/Cube Solver1/config.py"

    with open(config_path, "w", encoding="utf-8") as f:
        f.write("calibration_data = ")
        f.write(repr(calibration_data))  # repr 可寫入合法 Python 字典格式
        f.write("\n")

    t1 = t.Thread(target = task1)
    t2 = t.Thread(target = task2)
    
    t1.start()
    t2.start()

    t2.join()
    t1.join()
        

        
def SetPositionMode():
    xCoordinate_of_UpperLeft = position["xCoordinate_of_UpperLeft"]
    yCoordinate_of_UpperLeft = position["yCoordinate_of_UpperLeft"]
    xCoordinate_of_LowerRight = position["xCoordinate_of_LowerRight"]
    yCoordinate_of_LowerRight = position["yCoordinate_of_LowerRight"]
    print("Get the Origin Position!")
    bt.send("CoordinateSetting\n"+"{"
        + "xCoordinate_of_UpperLeft:"+str(xCoordinate_of_UpperLeft)+","
        +"yCoordinate_of_UpperLeft:"+str(yCoordinate_of_UpperLeft)+","
        +"xCoordinate_of_LowerRight:"+str(xCoordinate_of_LowerRight)+","
        +"yCoordinate_of_LowerRight:"+str(yCoordinate_of_LowerRight) + "}")
    #print("")
    stop_event = t.Event()
    def task1():
        if not cap.isOpened():
            print("❌ 相機打不開")
            return
        while not stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                print("❌ 拍照失敗")
                continue
            # 壓縮
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 50]
            result, encimg = cv2.imencode('.jpg', frame, encode_param)
            if not result:
                print("❌ 壓縮失敗")
                continue

            image_data = encimg.tobytes()
            #print(f"✅ 拍照與壓縮完成，共 {len(image_data)} bytes")

            # ⬇️ 傳送邏輯可以寫這裡
            send_image1(bt.GetClient_Sock(), image_data)

            time.sleep(0.01)  # 每秒拍一張（或根據需求調整）
    def task2():
        str_temp = bt.receive().split('\n')
        title = str_temp[0]

        json_part = str_temp[1].replace('\x00','')
        data = json.loads(json_part)

        position["xCoordinate_of_UpperLeft"] = int(data["xCoordinate_of_UpperLeft"])
        position["yCoordinate_of_UpperLeft"] = int(data["yCoordinate_of_UpperLeft"])
        position["xCoordinate_of_LowerRight"] = int(data["xCoordinate_of_LowerRight"])
        position["yCoordinate_of_LowerRight"] = int(data["yCoordinate_of_LowerRight"])

        config_path = "/home/sivs/Desktop/python_code/Cube Solver1/Config_Position.py"
        with open(os.path.abspath(config_path), "w", encoding="utf-8") as f:
            f.write("position = {\n")
            for p , data in position.items():
                f.write(f"'{p}': {data},\n")
            f.write("}\n")
        print("Json success")
        stop_event.set()  # 通知 task1 結束

            
    Color_Dectect_Motor()        
    t1 = t.Thread(target = task1)
    t2 = t.Thread(target = task2)
    
    t1.start()
    t2.start()

    t2.join()
    t1.join()
    All_Motor_Init(False)
    
def capture_and_compress():
    cap = cv2.VideoCapture(0)
    #time.sleep(1)

    ret, frame = cap.read()
    cap.release()
    if not ret:
        print("❌ 無法拍攝圖片")
        return None

    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 50]  # 調整壓縮比
    result, encimg = cv2.imencode('.jpg', frame, encode_param)
    #print("壓縮照片成功")
    if not result:
        print("❌ 壓縮失敗")
        return None
    #print("成功回傳照片bytes")
    return encimg.tobytes()

def send_image1(client_sock, image_data, chunk_size=2048):
    #global n
    try:
        length_prefix = struct.pack(">I", len(image_data))
        client_sock.send(length_prefix)
        print(f"📤 傳送長度成功，共 {len(image_data)} bytes")

        total = len(image_data)
        offset = 0
        #a = time.time()

        while offset < total:
            end = offset + chunk_size
            client_sock.send(image_data[offset:end])
            offset = end

        #b = time.time()
        #print(f"傳送第{n}張完畢，用時：{b - a:.2f} 秒")
        #n = n + 1
    except Exception as e:
        print(f"發送圖片錯誤：{e}")

def capture_loop():
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ 相機打不開")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ 拍照失敗")
                #continue

            # 壓縮
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 50]
            result, encimg = cv2.imencode('.jpg', frame, encode_param)
            if not result:
                print("❌ 壓縮失敗")
                #continue

            image_data = encimg.tobytes()
            #print(f"✅ 拍照與壓縮完成，共 {len(image_data)} bytes")

            # ⬇️ 傳送邏輯可以寫這裡
            send_image1(bt.GetServer_Sock(), image_data)

            time.sleep(0.01)  # 每秒拍一張（或根據需求調整）

    except KeyboardInterrupt:
        print("🔚 中斷拍照")

    finally:
        cap.release()
        print("📷 相機已關閉")

def LongTimeSet():
    set_servo_angle(pi, servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)
    set_servo_angle(pi, servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Middle.value,True,True)
    time.sleep(0.2)  

    
try:
    if(1):
        
        All_Motor_Init(False)
        bt.wait_for_connection()
        Pause_Servo()
        All_Motor_Init(False)
        print("Wait for String")
        NeedHint = 1
        while(1):
            if(NeedHint == 1):
                print("Wait for Mode")
                NeedHint = 0
            
            str_1 = bt.receive().split('\n')
            title = str_1[0]
            print("Title :" + title)
            match title:
                case "OK":
                    Solve_Cube()
                    NeedHint = 1
                case "SetMotorMode":
                    NeedHint = 1
                    pass
                case "SetPositionMode":
                    SetPositionMode()
                    NeedHint = 1
                case "SetColorMode":
                    Color_Setting()
                    NeedHint = 1
        

        All_Motor_Init(False)
            
    else:
        All_Motor_Init(True)
        time.sleep(1)
        #Color_Dectect_Motor()
        LongTimeSet()
        #set_servo_angle(pi,servo_pins[Servo_Position.L_Inside.value],Servo_Angle.L_Inside_CCW.value)
        
        
    time.sleep(2)
    print(str(current_angles))
    
except Exception as e:
    All_Motor_Init(0)
    print("Error",e)
except KeyboardInterrupt:
    All_Motor_Init(0)
    for pin in servo_pins:
        pi.set_servo_pulsewidth(pin, 0)
    pi.stop()
finally:
    #All_Motor_Init(0)
    # clear the resources and stop all servo
    for pin in servo_pins:
        pi.set_servo_pulsewidth(pin, 0)
    pi.stop()