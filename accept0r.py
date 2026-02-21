"""
BG3 Auto-Accept Multiplayer Join Script
Monitors screen every 5 seconds for the "Another Player Is Joining" prompt
and automatically clicks "Yes".

Requirements:
    pip install pyautogui pillow opencv-python numpy
"""

import time
import pyautogui
import numpy as np
import cv2
from PIL import ImageGrab
import sys

# Safety: move mouse to top-left corner to abort
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

# Text we look for to confirm the prompt is visible
PROMPT_TITLE = "Another Player Is Joining"

def capture_screen():
    """Capture the full screen as a numpy array (BGR for OpenCV)."""
    screenshot = ImageGrab.grab()
    return np.array(screenshot)

def find_text_on_screen(screen_np, search_text):
    """
    Try to locate the prompt using template matching on the "Yes" button color.
    Falls back to looking for the distinctive teal/blue button color.
    Returns (x, y) of the Yes button center, or None.
    """
    # The Yes button has a distinctive teal color: roughly RGB(70, 160, 170)
    # Convert to HSV for easier color detection
    hsv = cv2.cvtColor(screen_np, cv2.COLOR_RGB2HSV)

    # Teal/cyan hue range for the Yes button
    lower_teal = np.array([85, 80, 80])
    upper_teal = np.array([105, 255, 255])
    mask = cv2.inRange(hsv, lower_teal, upper_teal)

    # Find contours of teal regions
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        # The Yes button should be a reasonably sized rectangle
        # Scale-independent: between 0.1% and 5% of screen area
        screen_area = screen_np.shape[0] * screen_np.shape[1]
        if screen_area * 0.001 < area < screen_area * 0.05:
            x, y, w, h = cv2.boundingRect(cnt)
            aspect = w / h if h > 0 else 0
            # Buttons are wider than tall (aspect ratio 2:1 to 6:1)
            if 1.5 < aspect < 8:
                candidates.append((x, y, w, h, area))

    if not candidates:
        return None

    # Pick the largest teal candidate
    candidates.sort(key=lambda c: c[4], reverse=True)
    x, y, w, h = candidates[0][:4]
    center_x = x + w // 2
    center_y = y + h // 2

    # Sanity check: look above the button for a dark dialog area
    # (The dialog background is nearly black)
    check_y = max(0, y - 100)
    region_above = screen_np[check_y:y, max(0, x-50):x+w+50]
    if region_above.size > 0:
        avg_brightness = region_above.mean()
        # Dialog background should be dark (< 60 brightness)
        if avg_brightness > 80:
            return None  # Probably not the BG3 dialog

    return (center_x, center_y)


def try_pytesseract(screen_np):
    """
    Optional: use OCR to verify the prompt text is present.
    Returns True if the BG3 join prompt title is found.
    Skipped gracefully if tesseract is not installed.
    """
    try:
        import pytesseract
        from PIL import Image
        img = Image.fromarray(screen_np)
        text = pytesseract.image_to_string(img)
        return "Another Player Is Joining" in text or "joining your game" in text.lower()
    except Exception:
        return None  # OCR not available, skip verification


def check_and_click():
    """
    Take a screenshot, look for the Yes button, and click it if found.
    Returns True if clicked.
    """
    screen = capture_screen()
    result = find_text_on_screen(screen, PROMPT_TITLE)

    if result:
        yes_x, yes_y = result

        # Optional OCR verification (won't block if tesseract missing)
        ocr_result = try_pytesseract(screen)
        if ocr_result is False:
            # OCR ran and explicitly said it's NOT the prompt
            print("[INFO] Teal button found but OCR did not confirm BG3 prompt. Skipping.")
            return False

        print(f"[ACTION] Found join prompt! Clicking Yes at ({yes_x}, {yes_y})")
        pyautogui.moveTo(yes_x, yes_y, duration=0.3)
        pyautogui.click()
        return True

    return False


def main():
    interval = 5  # seconds between checks
    print("=" * 55)
    print("  BG3 Auto-Accept Multiplayer Join Script")
    print("=" * 55)
    print(f"Checking screen every {interval} seconds for join prompts.")
    print("Move mouse to TOP-LEFT corner of screen to abort (failsafe).")
    print("Press Ctrl+C to stop.\n")

    check_count = 0
    click_count = 0

    while True:
        try:
            check_count += 1
            clicked = check_and_click()
            if clicked:
                click_count += 1
                print(f"  Total auto-accepts so far: {click_count}")
                # Wait a bit longer after clicking to avoid double-clicks
                time.sleep(interval + 2)
            else:
                print(f"[CHECK #{check_count}] No prompt detected.")
                time.sleep(interval)

        except KeyboardInterrupt:
            print(f"\nStopped. Ran {check_count} checks, auto-accepted {click_count} time(s).")
            sys.exit(0)
        except pyautogui.FailSafeException:
            print("\nFail-safe triggered (mouse moved to corner). Exiting.")
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] {e}")
            time.sleep(interval)


if __name__ == "__main__":
    main()