import cv2
import os
import numpy as np
from pathlib import Path
from collections import Counter

def processVideo(path):
    output_dir = Path("static/TempImages")
    output_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_indices = [90, total_frames // 2, max(0, total_frames - 90)]
    frames = []
    frames_dir = []

    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if ret:
            save_path = output_dir / f"frame_{idx}.jpg"
            cv2.imwrite(str(save_path), frame)
            frames.append(frame)
            frames_dir.append(str(save_path))
    cap.release()

    library_path ='static/uploads'

    bestCounts = []
    bestTitles = []
    for tgt_img_dir in frames_dir:
        target_img = cv2.imread(tgt_img_dir)
        target_gray = cv2.cvtColor(target_img, cv2.COLOR_BGR2GRAY)
        gray_list = []
        gray_title = []

        for filename in os.listdir(library_path):
            filepath = os.path.join(library_path, filename)
            img = cv2.imread(filepath)
            if img is None:
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            gray_list.append(gray)
            gray_title.append(filename)

        sift = cv2.SIFT.create()
        kp_sift, desc_sift = sift.detectAndCompute(target_gray, None)
        if desc_sift is None:
            bestCounts.append(0)
            bestTitles.append(None)
            continue

        best_match = None
        best_title = None
        best_count = 0

        for i, (image, title) in enumerate(zip(gray_list, gray_title)):
            kp_sift2, desc_sift2 = sift.detectAndCompute(image, None)
            if desc_sift2 is None:
                continue
            sift_result = image.copy()
            sift_result = cv2.drawKeypoints(image, kp_sift2, sift_result, [0, 255, 0])

            flann_index_kdtree = 1
            index_params = dict(
                algorithm = flann_index_kdtree,
                tree = 5,
            )
            search_params = dict(
                search = 50,
            )
            flann = cv2.FlannBasedMatcher(index_params, search_params)
            matches = flann.knnMatch(desc_sift, desc_sift2, 2)
            mask = []
            good_matches = []

            for i in range(len(matches)):
                mask.append([0,0])

            for i, pair in enumerate(matches):
                if len(pair) < 2:
                    continue
                m, n = pair
                if m.distance < 0.7 * n.distance:
                    mask[i] = [1,0]
                    good_matches.append([m])
        
            img_res = cv2.drawMatchesKnn(
                target_img, kp_sift,
                image, kp_sift2,
                matches, None, [255, 0, 0],
                [0, 255, 0], mask
            )

            if len(good_matches) > best_count:
                best_count = len(good_matches)
                best_match = img_res
                best_title = title
        
        bestCounts.append(best_count)
        bestTitles.append(best_title)    

    for file in output_dir.iterdir():
        if file.is_file():
            file.unlink()

    valid_titles = [title for title in bestTitles if title is not None]
    if valid_titles:
        most_common = Counter(valid_titles).most_common(1)
        print(most_common)
        return(most_common[0][0])
    else:
        print("No Book Found")