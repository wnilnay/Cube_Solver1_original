import bluetooth
import struct
import time
import cv2
import numpy as np
import bluetooth_communication
n = 1

def send_image_to_android(image_path="test_compressed.jpg"):
    try:
        # ✅ 讀取並驗證圖片
        with open(image_path, "rb") as f:
            image_data = f.read()
        print(f"📷 讀取圖片成功，共 {len(image_data)} bytes")

        # 測試解壓是否成功
        img_check = cv2.imdecode(np.frombuffer(image_data, np.uint8), cv2.IMREAD_COLOR)
        if img_check is None:
            print("❌ 壓縮圖片有問題，無法解碼")
            return
        else:
            print("✅ 壓縮圖片可被正確解碼")

        # ✅ 建立藍牙伺服器
        server_sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
        server_sock.bind(("", 1))
        server_sock.listen(1)

        bluetooth.advertise_service(
            server_sock, "ImageSender",
            service_classes=[bluetooth.SERIAL_PORT_CLASS],
            profiles=[bluetooth.SERIAL_PORT_PROFILE]
        )

        print("🔵 等待連線...")
        client_sock, addr = server_sock.accept()
        print(f"✅ 已連線：{addr}")

        time.sleep(1)  # 給 Android 準備時間

        # ✅ 傳送資料
        length_prefix = struct.pack(">I", len(image_data))
        client_sock.send(length_prefix)
        print("📤 傳送長度成功")

        client_sock.sendall(image_data)
        print("📤 傳送圖片資料成功")

    except Exception as e:
        print(f"❌ 發送錯誤：{e}")

    finally:
        if 'client_sock' in locals():
            client_sock.close()
        if 'server_sock' in locals():
            server_sock.close()
        print("🔚 連線關閉")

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
    print("壓縮照片成功")
    if not result:
        print("❌ 壓縮失敗")
        return None
    print("成功回傳照片bytes")
    return encimg.tobytes()

def send_image1(client_sock, image_data, chunk_size=2048):
    global n
    try:
        length_prefix = struct.pack(">I", len(image_data))
        client_sock.send(length_prefix)
        print(f"📤 傳送長度成功，共 {len(image_data)} bytes")

        total = len(image_data)
        offset = 0
        a = time.time()

        while offset < total:
            end = offset + chunk_size
            client_sock.send(image_data[offset:end])
            offset = end

        b = time.time()
        print(f"傳送第{n}張完畢，用時：{b - a:.2f} 秒")
        n = n + 1
    except Exception as e:
        print(f"❌ 發送圖片錯誤：{e}")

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
                continue

            # 壓縮
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 50]
            result, encimg = cv2.imencode('.jpg', frame, encode_param)
            if not result:
                print("❌ 壓縮失敗")
                continue

            image_data = encimg.tobytes()
            print(f"✅ 拍照與壓縮完成，共 {len(image_data)} bytes")

            # ⬇️ 傳送邏輯可以寫這裡
            send_image1(client_sock, image_data)

            time.sleep(0.01)  # 每秒拍一張（或根據需求調整）

    except KeyboardInterrupt:
        print("🔚 中斷拍照")

    finally:
        cap.release()
        print("📷 相機已關閉")

# ✅ 建立藍牙伺服器
server_sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
server_sock.bind(("", 1))
server_sock.listen(1)

bluetooth.advertise_service(
    server_sock, "ImageSender",
    service_classes=[bluetooth.SERIAL_PORT_CLASS],
    profiles=[bluetooth.SERIAL_PORT_PROFILE]
)

print("等待連線...")
client_sock, addr = server_sock.accept()
print(f"已連線：{addr}")

capture_loop()
