import cv2
import numpy as np
import pytesseract

def processOCR(image_path):
    img = cv2.imread(image_path)
    if img is None:
        print("Error: Could not load image. Check the file path.")
    else:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        height, width, _ = img.shape
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        result = ""
        for i in range(len(data['text'])):
            text = data['text'][i].strip()
            if text:
                x = data['left'][i]
                y = data['top'][i]
                w = data['width'][i]
                h = data['height'][i]
                if y < height * 0.4 and text:
                    result += text + " "
        return result