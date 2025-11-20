import cv2

def compress_image(input_path, output_path, width=640, height=480, quality=80):
    # 讀取原始圖片
    img = cv2.imread(input_path)
    if img is None:
        print("讀取圖片失敗")
        return False

    # 縮小解析度
    resized_img = cv2.resize(img, (width, height))

    # JPEG 壓縮品質設定，quality 範圍 0-100，數字越小檔案越小
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]

    # 儲存壓縮後圖片
    result = cv2.imwrite(output_path, resized_img, encode_param)
    if result:
        print(f"圖片已壓縮並儲存到 {output_path}")
    else:
        print("圖片壓縮失敗")
    return result

# 範例用法
compress_image("test.jpg", "test_compressed.jpg", width=640, height=480, quality=70)
