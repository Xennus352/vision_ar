from OpenGL.GL import *
import math
import numpy as np
import cv2

class ARRenderer:
    def __init__(self, width, height):
        self.W, self.H = width, height
        self.camera_tex = glGenTextures(1)
        # Tracking active tabs/panels
        self.active_tabs = []  # List of strings: ["Browser", "3D Model", ...]
        self.font_textures = {} # stores dicts: {"name"; str, "tex": int}
        self.hovered_btn = -1

    def get_text_texture(self, text):
        """Generates an OpenGL texture from a string using OpenCV."""
        if text in self.font_textures:
            return self.font_textures[text]

        # Create a white image with black text
        img = np.zeros((64, 256, 4), dtype=np.uint8)
        cv2.putText(img, text, (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0, 255), 3)

        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 256, 64, 0, GL_RGBA, GL_UNSIGNED_BYTE, img)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

        self.font_textures[text] = tex_id
        return tex_id

    def draw_text(self, text, x, y, w, h):
        """Renders a text texture at a specific location."""
        tex_id = self.get_text_texture(text)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 1)
        glVertex2f(x - w / 2, y - h / 2)
        glTexCoord2f(1, 1)
        glVertex2f(x + w / 2, y - h / 2)
        glTexCoord2f(1, 0)
        glVertex2f(x + w / 2, y + h / 2)
        glTexCoord2f(0, 0)
        glVertex2f(x - w / 2, y + h / 2)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def draw_background(self, rgb_frame):
        # draw_background
        glColor4f(1.0, 1.0, 1.0, 1.0)
        gl_frame = np.ascontiguousarray(np.flip(rgb_frame, axis=0), dtype=np.uint8)
        glBindTexture(GL_TEXTURE_2D, self.camera_tex)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, self.W, self.H, 0, GL_RGB, GL_UNSIGNED_BYTE, gl_frame)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, self.W, 0, self.H, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glEnable(GL_TEXTURE_2D)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0)
        glVertex2f(0, 0)
        glTexCoord2f(1, 0)
        glVertex2f(self.W, 0)
        glTexCoord2f(1, 1)
        glVertex2f(self.W, self.H)
        glTexCoord2f(0, 1)
        glVertex2f(0, self.H)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def draw_rounded_rect(self, x, y, width, height, radius, color):
        glColor4f(*color)
        glBegin(GL_POLYGON)
        for angle in np.linspace(math.pi, 1.5 * math.pi, 10):
            glVertex2f(x - width / 2 + radius + radius * math.cos(angle),
                       y - height / 2 + radius + radius * math.sin(angle))
        for angle in np.linspace(1.5 * math.pi, 2 * math.pi, 10):
            glVertex2f(x + width / 2 - radius + radius * math.cos(angle),
                       y - height / 2 + radius + radius * math.sin(angle))
        for angle in np.linspace(0, 0.5 * math.pi, 10):
            glVertex2f(x + width / 2 - radius + radius * math.cos(angle),
                       y + height / 2 - radius + radius * math.sin(angle))
        for angle in np.linspace(0.5 * math.pi, math.pi, 10):
            glVertex2f(x - width / 2 + radius + radius * math.cos(angle),
                       y + height / 2 - radius + radius * math.sin(angle))
        glEnd()

    def draw_dock_system(self, markers_dict, cursor_pos, is_clicked, is_pinching):
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        ogl_cursor_y = self.H - cursor_pos[1]
        cursor_x = cursor_pos[0]

        if 42 in markers_dict:
            mx, my = markers_dict[42]
            dock_y = (self.H - my) + 130

            # DRAW DOCK
            glPushMatrix()
            glTranslatef(mx, dock_y, 0)
            self.draw_rounded_rect(0, 0, 400, 80, 40, (0.05, 0.05, 0.05, 0.6))

            buttons = ["Browser", "3D Model", "Settings", "Music"]
            for i, name in enumerate(buttons):
                bx = -135 + (i * 90)
                dist = math.sqrt((cursor_x - (mx + bx)) ** 2 + (ogl_cursor_y - dock_y) ** 2)
                hover = dist < 40

                if hover and is_clicked:
                    if name not in self.active_tabs:
                        self.active_tabs.append(name)
                    else:
                        self.active_tabs.remove(name)

                # Draw specialized icons
                scale = 1.3 if hover else 1.0
                alpha = 0.9 if hover else 0.5
                self._draw_special_icon(bx, 0, name, scale, (1, 1, 1, alpha))
            glPopMatrix()

            # DRAW ACTIVE TABS (with smart positioning)
            for i, tab_name in enumerate(self.active_tabs):
                # Logic: First tab goes top, 2nd goes left, 3rd goes right
                if i == 0:
                    ox, oy = 0, 250  # Top
                elif i == 1:
                    ox, oy = -450, 200  # Left
                elif i == 2:
                    ox, oy = 450, 200  # Right
                else:
                    ox, oy = 0, -200  # Bottom (if 4th)

                glPushMatrix()
                glTranslatef(mx + ox, dock_y + oy, 0)

                # Tab Background (White Glass style from your image)
                self.draw_rounded_rect(0, 0, 350, 300, 45, (1.0, 1.0, 1.0, 0.9))

                # Tab titles
                self.draw_text(tab_name, 0, 100, 180, 45)

                # Bottom Move Handle (Black bar from your image)
                self.draw_rounded_rect(0, -170, 160, 10, 5, (0.2, 0.2, 0.2, 0.8))

                # Close Button (Circle with X)
                dist_close = math.sqrt((cursor_x - (mx + ox - 140)) ** 2 + (ogl_cursor_y - (dock_y + oy - 110)) ** 2)
                close_hover = dist_close < 20
                if close_hover and is_clicked:
                    self.active_tabs.remove(tab_name)

                self._draw_icon(-140, -110, 0.6, (0.8, 0.2, 0.2, 1.0) if close_hover else (0.1, 0.1, 0.1, 1.0))
                glPopMatrix()

        glDisable(GL_BLEND)

    def _draw_special_icon(self, x, y, type, scale, color):
        glColor4f(*color)
        s = 25 * scale
        if type == "Browser":  # Globe
            self._draw_icon(x, y, scale, color)
            glLineWidth(2)
            glBegin(GL_LINES)
            glVertex2f(x - s, y)
            glVertex2f(x + s, y)
            glEnd()
        elif type == "3D Model":  # Cube
            glBegin(GL_LINE_LOOP)
            glVertex2f(x - s, y - s)
            glVertex2f(x + s, y - s)
            glVertex2f(x + s, y + s)
            glVertex2f(x - s, y + s)
            glEnd()
        elif type == "Settings":  # Gear
            for i in range(8):
                glPushMatrix()
                glTranslatef(x, y, 0)
                glRotatef(i * 45, 0, 0, 1)
                self.draw_rounded_rect(s, 0, 15 * scale, 10 * scale, 2, color)
                glPopMatrix()
        else:  # Default Circle
            self._draw_icon(x, y, scale, color)

    def _draw_icon(self, x, y, scale, color):
        glColor4f(*color)
        glBegin(GL_POLYGON)
        for i in range(20):
            a = 2 * math.pi * i / 20
            glVertex2f(x + 25 * scale * math.cos(a), y + 25 * scale * math.sin(a))
        glEnd()