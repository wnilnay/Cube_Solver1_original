import pigpio
import cv2
import time
import threading as t
import re
import numpy as np
import json
import struct
import os

from Bluetooth.bluetooth_communication import BluetoothHandler
from Motor.Servo_Control import Servo_Controller
from Color.color_dectect import ColorDetector


from config import servo_pins


from Config_Servo import calibration_data
from Config_Color import user_color_ranges
from Config_Position import position

from Motor.Servo_Control import Servo_Angle
from Motor.Servo_Control import Servo_Position

pi = pigpio.pi()

bt = BluetoothHandler()
sc = Servo_Controller(pi,calibration_data,servo_pins)
cap = cv2.VideoCapture(0)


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
    x1, y1 = position["xCoordinate_of_UpperLeft"],position["yCoordinate_of_UpperLeft"]
    x2, y2 = position["xCoordinate_of_LowerRight"],position["yCoordinate_of_LowerRight"]
    def Detect():
        ret, frame = cap.read()  # 從攝像頭讀取影像

        roi = frame[y1:y2, x1:x2]  # 根據輸入的座標取得ROI區域
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)  # 將ROI轉換為HSV顏色空間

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
        
        # 如果需要，可以輸出每個區塊的顏色（例如，從1到9）
        for i, color in enumerate(colors_in_blocks):
            Color_Array[Count][i] = color
            print(f"{Count}: 區塊 {i + 1}: {color}")
        
    Detect()
    Count = Count + 1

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
        sc.Turn_Right(n,d)
        print(txt,"d=",d,"n=",n)
    elif('D' in txt):
        d = 1
        if("'" in txt):
            d = d * -1
        sc.Turn_Down(n,d)
        print(txt,"d=",d,"n=",n)
    elif('L' in txt):
        d = 1
        if("'" in txt):
            d = d * -1
        sc.Turn_Left(n,d)
        print(txt,"d=",d,"n=",n)
    elif('U' in txt):
        d = 1
        if("'" in txt):
            d = -1
        sc.Turn_Top(n,d)
        print(txt,"d=",d,"n=",n)
    elif('F' in txt):
        d = 1
        if("'" in txt):
            d = -1
        sc.Turn_Front(n,d)
        print(txt,"d=",d,"n=",n)
    elif('B' in txt):
        d = 1
        if("'" in txt):
            d = -1
        sc.Turn_Back(n,d)
        print(txt,"d=",d,"n=",n)
    bt.send("next\n\0")
    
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
        sc.set_servo_angle( servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value,True,True)
        sc.set_servo_angle( servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
        sc.set_servo_angle( servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
        sc.set_servo_angle( servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
        time.sleep(0.5)
        sc.set_servo_angle( servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
        sc.set_servo_angle( servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)
        
    ''''
    1. let the up outside back
    2. let the up inside to cw
    3.4.5. let the right & left inside middle
    6. let the right outside back
    7. let the left outside middle
    8. let the down ousdie go
    '''
    sc.set_servo_angle(servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_CW.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)        
    sc.set_servo_angle(servo_pins[Servo_Position.D_Inside.value],Servo_Angle.D_Inside_Middle.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    #sendString("Put the Rubik's Cube on the robot!")
        
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    
    t11.start()
    t11.join()
    
def start_check_color():
    GetColor()
    time.sleep(0.2)
    for i in range(0,3,1):
        sc.Y(1)
        time.sleep(0.3)
        GetColor()
        time.sleep(0.15)

    sc.Y(-1)
    time.sleep(0.2)
    sc.X(1)
    time.sleep(0.2)
    GetColor()
    time.sleep(0.6)
    sc.X(2)
    time.sleep(0.4)
    GetColor()
    bt.SendColor(Color_Array)
    time.sleep(0.4)
    sc.X(1,1)
    
def GetColor():
    sc.wait_color()
    time.sleep(0.1)
    DetectColor()
    sc.L_R_Go()
    
    sc.set_servo_angle(servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value ,True,True)
    time.sleep(0.2)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value ,True,True)
    time.sleep(0.2)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value ,True,True)
    time.sleep(0.2)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
    time.sleep(0.2)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)

def Test():
    sc.set_servo_angle(servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Middle.value,False,True)
    time.sleep(1)
    sc.set_servo_angle(servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Back.value,True,True)
    time.sleep(1)
    
def Color_Dectect_Motor():
    sc.All_Outside_Go()
    time.sleep(1.5)
    sc.L_R_Go()
    sc.set_servo_angle(servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    time.sleep(0.4)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Insdie_CW.value,True,True)
    time.sleep(0.4)
    sc.set_servo_angle(servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    time.sleep(0.5)
    sc.L_R_Back()

def Solve_Cube():
    global Count
    global Color_Array
    Count = 0
    Color_Array =[[None for _ in range(9)]for _ in range(6)]


    sc.All_Motor_Init(True)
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
        sc.All_Motor_Init(0)
        print("Error")
    else:
        Decode_String(solve)

    sc.All_Motor_Init(0)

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
    Top = Bottom = Left = Right = 180
    stop_event = t.Event()
    def task1():
        nonlocal Top, Bottom , Left , Right 
        sc.All_Outside_Back()
        while not stop_event.is_set():
            str_temp1 = bt.receive().split('\x00')
            str_temp = str_temp1[0].split('\n')
            #print(str(str_temp))
            title_part = str_temp[0]
            if(title_part == "EndMotorMode"):
                print(title_part)
                stop_event.is_set()
                break
            elif(title_part == "MotorSetting"):
                #str_temp2 = str_temp1[-1]
                json_part = str_temp[1].replace('\x00','')
                print(json_part)
                json_part.replace('MotorSetting','')
                # 解析內部 JSON
                data = json.loads(json_part)
                Top = int(data["MotorTop"])
                Bottom = int(data["MotorBottom"])
                Left = int(data["MotorLeft"])
                Right = int(data["MotorRight"])
                print(f"angle : {Top}  {Bottom}  {Left}  {Right}")
                sc.set_servo_angle(servo_pins[0],Top)
                sc.set_servo_angle(servo_pins[2],Bottom)
                sc.set_servo_angle(servo_pins[4],Left)
                sc.set_servo_angle(servo_pins[6],Right)
            else:
                print(str_temp1)
    t1 = t.Thread(target = task1)
    t1.start()
    t1.join()
    print("t1 end")

    config_path = "/home/sivs/Desktop/python_code/Cube Solver1/Config_Angle.py"
    writing_data = {"Top":Top,"Bottom":Bottom,"Left":Left,"Right":Right}
    with open(os.path.abspath(config_path), "w", encoding="utf-8") as f:
        f.write("Outside_Angle = ")
        f.write(repr(writing_data))  # repr 可寫入合法 Python 字典格式
        f.write("\n")
        print("writing the angle success")
    

        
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
    sc.All_Motor_Init(False)
    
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

def TestMotor():
    sc.Test_Inside()
    time.sleep(1)
    #sc.Test_Outside()
    #time.sleep(1)
    sc.U_D_Go()
    time.sleep(1)
    sc.L_R_Go()
    time.sleep(1)
    sc.U_D_Back()
    time.sleep(1)
    sc.U_D_Go()
    time.sleep(1)
    sc.L_R_Back()
    time.sleep(1)
    sc.All_Motor_Init(False)
    bt.send("EndTestMotorMode\n\0")

NeedHint = 1

try:
    if(1):

        if(NeedHint == 1):
            print("Wait for Mode")
            NeedHint = 0
        sc.All_Motor_Init(False)
        bt.wait_for_connection()
        sc.Pause_Servo()
        print("Wait for Mode String")
        while(1):

            str_1 = bt.receive().split('\n')
            title = str_1[0]
            #print("Title :" + title)
            match title:
                case "OK":
                    NeedHint = 1
                    Solve_Cube()
                case "SetMotorMode":
                    NeedHint = 1
                    SetMotorMode()
                case "SetPositionMode":
                    NeedHint = 1
                    SetPositionMode()
                case "SetColorMode":
                    NeedHint = 1
                    Color_Setting()
                case "TestMotorMode":
                    NeedHint = 1
                    TestMotor()



        sc.All_Motor_Init(False)
            
    else:
        sc.All_Motor_Init(False)
        time.sleep(1)
        #sc.Test_Outside()
        sc.All_Outside_Go()
        #set_servo_angle(pi,servo_pins[Servo_Position.L_Inside.value],Servo_Angle.L_Inside_CCW.value)
        
    time.sleep(2)
    print(str(sc.current_angles))
    sc.LongTimeSet()
    
except Exception as e:
    sc.All_Motor_Init(0)
    print("Error",e)
except KeyboardInterrupt:
    sc.All_Motor_Init(0)
    for pin in servo_pins:
        pi.set_servo_pulsewidth(pin, 0)
    pi.stop()
    #All_Motor_Init(0)
    # clear the resources and stop all servo
    for pin in servo_pins:
        pi.set_servo_pulsewidth(pin, 0)
    pi.stop()