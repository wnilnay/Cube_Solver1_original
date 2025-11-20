import bluetooth

class BluetoothHandler:
    def __init__(self, port=1):
        self.server_sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
        uuid = "00001101-0000-1000-8000-00805f9b34fb"
        self.server_sock.bind(("", port))
        self.server_sock.listen(1)
        bluetooth.advertise_service(self.server_sock, "RaspiBTServer",
            service_id = uuid,
            service_classes = [uuid, bluetooth.SERIAL_PORT_CLASS],
            profiles = [bluetooth.SERIAL_PORT_PROFILE]
            )
        self.client_sock = None
        self.is_connected = False

    def wait_for_connection(self):
        print("等待藍牙連接中...")
        self.client_sock, addr = self.server_sock.accept()
        self.is_connected = True
        print(f"已連線：{addr}")

    def send(self, message:str):
        if self.is_connected:
            self.client_sock.send(message + '\0')

    def receive(self):
        if self.is_connected:
            return self.client_sock.recv(1024).decode()
        
    def SendColor(self,Color_Array):
        result_array =[[None for _ in range(9)]for _ in range(6)]
        # U R F D L B
        Color_Array[4].reverse()
        Color_Array[5].reverse()
        result_array[0] = Color_Array[4]
        result_array[1] = Color_Array[1]
        result_array[2] = Color_Array[2]
        result_array[3] = Color_Array[5]
        result_array[4] = Color_Array[3]
        result_array[5] = Color_Array[0]
        print(result_array)
        string = "".join(map(str,[num for row in result_array for num in row]))
        print(string)
        self.send("Color"+"\n"+string+"\0")

    def GetServer_Sock(self):
        return self.server_sock
    
    def GetClient_Sock(self):
        return self.client_sock
    
