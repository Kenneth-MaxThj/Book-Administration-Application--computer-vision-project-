import cv2
import os
import numpy as np
from collections import Counter

def processVideo(path):
    MIN_MATCHES = 20
    start = os.times()
    library_path = '/static/uploads'
    sift = cv2.SIFT.create()

    index_params = dict(
        algorithm=1,
        trees=5
    )

    search_params = dict(
        checks=50
    )

    flann = cv2.FlannBasedMatcher(
        index_params,
        search_params
    )

    library_descriptors = []

    for filename in os.listdir(library_path):
        filepath = os.path.join(library_path, filename)

        img = cv2.imread(filepath)

        if img is None:
            continue

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        kp_sift2, desc_sift2 = sift.detectAndCompute(gray, None)

        if desc_sift2 is not None:
            library_descriptors.append(
                (filename, kp_sift2, desc_sift2)
            )

    cap = cv2.VideoCapture(path)

    if not cap.isOpened():
        print("Cannot open video")
        return None

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    frame_indices = list(dict.fromkeys([
        90,
        total_frames // 2,
        max(0, total_frames - 90)
    ]))

    bestTitles = []

    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()

        if not ret:
            continue

        target_gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        kp_sift, desc_sift = sift.detectAndCompute(
            target_gray,
            None
        )

        if desc_sift is None:
            continue

        best_title = None
        best_count = 0

        for title, kp_sift2, desc_sift2 in library_descriptors:

            matches = flann.knnMatch(
                desc_sift,
                desc_sift2,
                k=2
            )

            good_matches = []

            for pair in matches:
                if len(pair) < 2:
                    continue

                m, n = pair

                if m.distance < 0.7 * n.distance:
                    good_matches.append(m)

            if len(good_matches) > best_count:
                best_count = len(good_matches)
                best_title = title

        if best_count > MIN_MATCHES:
            print(f"{best_title}: {best_count}")
            bestTitles.append(best_title)

    cap.release()
    end = os.times()

    print(f"User CPU time: {end.user - start.user:.4f}s")
    print(f"System CPU time: {end.system - start.system:.4f}s")

    if bestTitles:
        most_common = Counter(bestTitles).most_common(1)
        print(most_common)
        return most_common[0][0]

    print("No Book Found")
    return None
