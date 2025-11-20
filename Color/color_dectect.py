import cv2
import numpy as np
from config import color_ranges

class ColorDetector:
    Count = 0
    def __init__(self, cam_index=0):
        self.cap = cv2.VideoCapture(cam_index)
        self.Color_Array =[[None for _ in range(9)]for _ in range(6)]

    def detect_colors(self, x1=43, y1=143, x2=698, y2=780,isdevelop = False):
        global Count
        ret, frame = self.cap.read()
        roi = frame[y1:y2, x1:x2]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        block_w = (x2 - x1) // 3
        block_h = (y2 - y1) // 3
        result = []

        for row in range(3):
            for col in range(3):
                x_start, y_start = col * block_w, row * block_h
                x_end, y_end = (col+1)*block_w, (row+1)*block_h
                hsv_block = hsv[y_start:y_end, x_start:x_end]

                detected = self._detect_block_color(hsv_block)
                result.append(detected)
        # 如果需要，可以輸出每個區塊的顏色（例如，從1到9）
        if(isdevelop == True):
            for i, color in enumerate(result):
                self. Color_Array[Count][i] = color
                print(f"{Count}: 區塊 {i + 1}: {color}")
        Count = Count + 1
        return result

    def _detect_block_color(self, hsv_roi):
        max_area = 0
        detected_color = "unknown"
        for color, (lower, upper) in color_ranges.items():
            mask = cv2.inRange(hsv_roi, np.array(lower), np.array(upper))
            area = cv2.countNonZero(mask)
            if area > max_area:
                max_area = area
                detected_color = color
        return detected_color
    def GetCap(self):
        return self.cap
