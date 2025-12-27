import glfw
import cv2
import math
from vision_engine import VisionEngine
from renderer import ARRenderer
from OpenGL.GL import *

W, H = 1280, 720


def main():
    if not glfw.init(): return
    window = glfw.create_window(W, H, "Vision Pro AR", None, None)
    glfw.make_context_current(window)

    cap = cv2.VideoCapture(1)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 150)  # Range varies by camera
    cap.set(cv2.CAP_PROP_GAIN, 100)
    vision = VisionEngine(W, H)
    renderer = ARRenderer(W, H)

    # State tracking to prevent "Rapid-Fire" clicking
    was_pinching = False

    while not glfw.window_should_close(window):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.resize(frame, (W, H))

        rgb_frame, cursor_pos, markers_dict = vision.process_frame(frame)

        is_clicked = False
        is_pinching = False
        results = vision.hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            lms = results.multi_hand_landmarks[0].landmark
            # Calculate finger distance for pinch Sensitivity set to 0.04 for better response
            pinch_dist = math.sqrt((lms[8].x - lms[4].x) ** 2 + (lms[8].y - lms[4].y) ** 2)
            is_pinching = pinch_dist < 0.04

            # TRIGGER ONLY ONCE PER PINCH
            if is_pinching and not was_pinching:
                is_clicked = True
            was_pinching = is_pinching
        else:
            was_pinching = False

        renderer.draw_background(rgb_frame)
        renderer.draw_dock_system(markers_dict, cursor_pos, is_clicked, is_pinching)

        glfw.swap_buffers(window)
        glfw.poll_events()

    cap.release()
    glfw.terminate()


if __name__ == "__main__":
    main()