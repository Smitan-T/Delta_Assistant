import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import time

class UI:
    def __init__(self):
        self.width = 800
        self.height = 600
        self.canvas = np.zeros((self.height, self.width, 3), dtype="uint8")
        self.status = "INITIALIZING"
        self.last_input = ""
        self.last_response = ""
        self.typing_buffer = ""
        self.running = True
        self.click_event = None
        
        # Set mouse callback
        cv2.namedWindow("DELTA HUD")
        cv2.setMouseCallback("DELTA HUD", self.on_mouse)

    def on_mouse(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            # Check for button clicks
            # Mute Delta Button: (350, 25) to (480, 55)
            if 350 <= x <= 480 and 25 <= y <= 55:
                self.click_event = "TOGGLE_MUTE"
            
            # Mute Mic Button: (500, 25) to (630, 55)
            elif 500 <= x <= 630 and 25 <= y <= 55:
                self.click_event = "TOGGLE_MIC"

            # Stop Talking Button: (650, 550) to (780, 580)
            elif 650 <= x <= 780 and 550 <= y <= 580:
                self.click_event = "STOP_TALKING"

    def update_status(self, status):
        self.status = status

    def update_conversation(self, user_input, ai_response):
        self.last_input = user_input
        self.last_response = ai_response

    def draw_text(self, image, text, position, font_size=20, color=(0, 255, 255)):
        # Convert to PIL Image
        pil_im = Image.fromarray(image)
        draw = ImageDraw.Draw(pil_im)
        try:
            # Use a default font, or load a specific one if available
            font = ImageFont.truetype("arial.ttf", font_size)
        except IOError:
            font = ImageFont.load_default()
        
        draw.text(position, text, font=font, fill=color)
        return np.array(pil_im)

    def render(self):
        # Clear canvas
        self.canvas[:] = (0, 0, 0)
        
        # Draw HUD elements
        cv2.rectangle(self.canvas, (10, 10), (self.width-10, self.height-10), (0, 255, 0), 2)
        
        # Draw Status
        self.canvas = self.draw_text(self.canvas, f"STATUS: {self.status}", (30, 30), 24, (0, 255, 0))
        
        # Draw Conversation
        if self.last_input:
            self.canvas = self.draw_text(self.canvas, f"USER: {self.last_input}", (30, 100), 18, (255, 255, 255))
        
        if self.last_response:
            # Simple word wrap for response
            words = self.last_response.split()
            lines = []
            current_line = []
            for word in words:
                current_line.append(word)
                if len(" ".join(current_line)) > 60: # Rough char limit
                    lines.append(" ".join(current_line))
                    current_line = []
            if current_line:
                lines.append(" ".join(current_line))
            
            y = 140
            for line in lines[:10]: # Limit lines
                self.canvas = self.draw_text(self.canvas, f"DELTA: {line}", (30, y), 18, (0, 255, 255))
                y += 25

        # Draw Time
        now = time.strftime("%H:%M:%S")
        self.canvas = self.draw_text(self.canvas, now, (self.width - 150, 30), 24, (0, 255, 0))

        # Draw Mute Buttons
        # Mute Delta Button
        mute_color = (0, 0, 255) if hasattr(self, 'is_muted') and self.is_muted else (0, 255, 0)
        cv2.rectangle(self.canvas, (350, 25), (480, 55), mute_color, 2)
        self.canvas = self.draw_text(self.canvas, "MUTE DELTA", (360, 30), 16, mute_color)
        
        # Mute Mic Button
        mic_color = (0, 0, 255) if hasattr(self, 'is_listening_muted') and self.is_listening_muted else (0, 255, 0)
        cv2.rectangle(self.canvas, (500, 25), (630, 55), mic_color, 2)
        self.canvas = self.draw_text(self.canvas, "MUTE MIC", (510, 30), 16, mic_color)

        # Stop Talking Button
        cv2.rectangle(self.canvas, (650, 550), (780, 580), (0, 0, 255), 2)
        self.canvas = self.draw_text(self.canvas, "STOP TALK", (660, 555), 16, (0, 0, 255))

        # Draw Typing Buffer
        if self.typing_buffer:
             self.canvas = self.draw_text(self.canvas, f"> {self.typing_buffer}_", (30, self.height - 50), 20, (255, 255, 0))
        else:
             self.canvas = self.draw_text(self.canvas, "Press keys to type...", (30, self.height - 50), 16, (100, 100, 100))

        cv2.imshow("DELTA HUD", self.canvas)
        
        # Check for mouse click events first
        if self.click_event:
            event = self.click_event
            self.click_event = None
            return event

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            self.running = False
        elif key == 13: # Enter
            if self.typing_buffer:
                text = self.typing_buffer
                self.typing_buffer = ""
                return text
        elif key == 8: # Backspace
            self.typing_buffer = self.typing_buffer[:-1]
        elif key < 255 and key >= 32: # Printable chars
            self.typing_buffer += chr(key)
            
        return None
            
    def close(self):
        cv2.destroyAllWindows()
