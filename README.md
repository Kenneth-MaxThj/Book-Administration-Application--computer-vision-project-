INSTALL TESSERACT OCR ENGINE FIRST!!!
Repo Link: https://github.com/tesseract-ocr/tesseract
Legacy Eng Data: https://github.com/tesseract-ocr/tessdata -> Get the eng.traineddata file and put it inside the tessdata folder where you installed the Tesseract engine. This is required to use the legacy version of the engine (to keep it classical), which the newer language data does not support.

I recommend following this tutorial: 
https://www.youtube.com/watch?v=HNCypVfeTdw

Notes: 
1. I installed the english and Indonesian language pack
2. After installing the OCR engine and Pillow, you can immediately install dependencies in the requirements.txt file. It is the Bina Nusantara issued computer vision environment with the addition of pytesseract as a python wrapper for the OCR engine.
3. (IMPORTANT) Add a static folder, with 3 child folders "TempImages", "TempVideos", "uploads"
