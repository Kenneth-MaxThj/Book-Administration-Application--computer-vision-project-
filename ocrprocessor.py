import cv2
import numpy as np
import pytesseract
import os

def processOCR(image_path):
    start = os.times()
    img = cv2.imread(image_path)
    if img is None:
        print("Error: Could not load image. Check the file path.")
    else:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(
            img,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        data = pytesseract.image_to_data(
            thresh,
            lang='eng',
            config='--oem 0 --psm 3',
            output_type=pytesseract.Output.DICT
        )

        result = ""
        for i in range(len(data['text'])):
            text = data['text'][i].strip()
            if text:
                result += text + " "
        end = os.times()
        print(f"User CPU time: {end.user - start.user:.4f}s")
        print(f"System CPU time: {end.system - start.system:.4f}s")
        return result