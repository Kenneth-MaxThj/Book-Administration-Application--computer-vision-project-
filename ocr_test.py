import cv2
import numpy as np
import pytesseract

img = cv2.imread('test.jpg')
img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

_, thresh = cv2.threshold(
    img,
    0,
    255,
    cv2.THRESH_BINARY + cv2.THRESH_OTSU
)

data = pytesseract.image_to_data(
    thresh,
    config='--oem 0 --psm 3',
    output_type=pytesseract.Output.DICT
)

for i in range(len(data['text'])):
    text = data['text'][i].strip()
    if text:
        print(text)