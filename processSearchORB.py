import cv2
import os
import numpy as np
import tempfile
from collections import Counter

def processVideoOrb(path, library_images):
    MIN_MATCHES = 20
    start = os.times()
    with tempfile.TemporaryDirectory() as temp_dir:
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            print("Cannot open video")
            return None

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total_frames <= 0:
            cap.release()
            return None

        frame_indices = list(dict.fromkeys([
            min(90, total_frames - 1),
            total_frames // 2,
            max(0, total_frames - 90)
        ]))

        frames = []

        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()

            if ret:
                frames.append(frame)

        cap.release()

        gray_list = []
        gray_title = []

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        for book_url, filepath in library_images:
            img = cv2.imread(filepath)

            if img is None:
                continue

            gray = cv2.cvtColor(
                img,
                cv2.COLOR_BGR2GRAY
            )

            gray = clahe.apply(gray)

            gray_list.append(gray)
            gray_title.append(book_url)

        orb = cv2.ORB.create(
            nfeatures=2000,
            scaleFactor=1.2,
            nlevels=8,
            fastThreshold=10
        )

        bf = cv2.BFMatcher(cv2.NORM_HAMMING)

        bestTitles = []

        for frame_index, frame in enumerate(frames):
            target_gray = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2GRAY
            )
            target_gray = clahe.apply(target_gray)

            kp_orb, desc_orb = orb.detectAndCompute(
                target_gray,
                None
            )

            if desc_orb is None:
                continue

            best_title = None
            best_count = 0

            for i, (image, title) in enumerate(
                zip(gray_list, gray_title)
            ):

                kp_orb2, desc_orb2 = orb.detectAndCompute(
                    image,
                    None
                )

                if desc_orb2 is None:
                    continue

                matches = bf.knnMatch(
                    desc_orb,
                    desc_orb2,
                    k=2
                )

                good_matches = []

                for pair in matches:

                    if len(pair) < 2:
                        continue

                    m, n = pair

                    if m.distance < 0.75 * n.distance:
                        good_matches.append(m)

                inliers = 0

                if len(good_matches) >= 4:
                    src_pts = np.float32([
                        kp_orb[m.queryIdx].pt
                        for m in good_matches
                    ]).reshape(-1, 1, 2)

                    dst_pts = np.float32([
                        kp_orb2[m.trainIdx].pt
                        for m in good_matches
                    ]).reshape(-1, 1, 2)

                    H, mask = cv2.findHomography(
                        src_pts,
                        dst_pts,
                        cv2.RANSAC,
                        7.0
                    )

                    if H is not None and mask is not None:
                        inliers = int(mask.sum())

                        result = cv2.drawMatches(
                            target_gray,
                            kp_orb,
                            image,
                            kp_orb2,
                            good_matches,
                            None,
                            matchesMask=mask.ravel().tolist(),
                            flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS
                        )

                        cv2.imwrite(
                            os.path.join(
                                temp_dir,
                                f"matches_{frame_index}_{i}.jpg"
                            ),
                            result
                        )

                inlier_ratio = (
                    inliers / len(good_matches)
                    if good_matches else 0
                )

                if inliers >= MIN_MATCHES and inlier_ratio >= 0.5:
                    score = inliers * inlier_ratio

                    if score > best_count:
                        best_count = score
                        best_title = title

                print("Target keypoints:", len(kp_orb))
                print("Good matches:", len(good_matches))
                print("RANSAC inliers:", inliers)

            if best_title is not None:
                bestTitles.append(best_title)

        end = os.times()

        print(f"User CPU time: {end.user - start.user:.4f}s")
        print(f"System CPU time: {end.system - start.system:.4f}s")

        if bestTitles:

            most_common = Counter(bestTitles).most_common(1)

            print(most_common)

            return most_common[0][0]

        else:
            print("No Book Found")
            return None
