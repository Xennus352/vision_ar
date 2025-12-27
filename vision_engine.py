import cv2
import cv2.aruco as aruco
import mediapipe as mp
import numpy as np


class VisionEngine:
    def __init__(self, width, height):
        self.W, self.H = width, height
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_6X6_250)
        self.parameters = aruco.DetectorParameters()

    def process_frame(self, frame):
        # Convert to Grayscale for contrast enhancement
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        # This helps 'pop' the ArUco markers out in low light
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced_gray = clahe.apply(gray)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hand_results = self.hands.process(rgb_frame)
        cursor_pos = [-1000, -1000]
        if hand_results.multi_hand_landmarks:
            lms = hand_results.multi_hand_landmarks[0].landmark
            cursor_pos = [lms[8].x * self.W, lms[8].y * self.H]

        corners, ids, _ = aruco.detectMarkers(frame, self.aruco_dict, parameters=self.parameters)

        markers_dict = {}
        if ids is not None:
            for i, marker_id in enumerate(ids.flatten()):
                c = corners[i][0]
                center = (int(np.mean(c[:, 0])), int(np.mean(c[:, 1])))
                markers_dict[marker_id] = center

        return rgb_frame, cursor_pos, markers_dict