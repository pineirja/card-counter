"""
Card Counter - Hi-Lo Screen Monitor
Monitors your screen for card values and maintains a running count.

Hi-Lo System:
  2, 3, 4, 5, 6  -> +1
  7, 8, 9        ->  0
  10, J, Q, K, A -> -1

Requirements:
  - Python 3.8+
  - Tesseract OCR installed on your system
  - pip install -r requirements.txt

Usage:
  python card_counter.py              (monitors full screen)
  python card_counter.py --region     (lets you select a screen region)
"""

import re
import time
import sys
import threading
from collections import deque

import numpy as np
import cv2
import mss
import pytesseract
from PIL import Image


# --- Hi-Lo card values ---
CARD_VALUES = {
    '2': +1, '3': +1, '4': +1, '5': +1, '6': +1,
    '7': 0, '8': 0, '9': 0,
    '10': -1,
    'j': -1, 'jack': -1,
    'q': -1, 'queen': -1,
    'k': -1, 'king': -1,
    'a': -1, 'ace': -1,
}

# Patterns to match card values in OCR text
CARD_PATTERN = re.compile(
    r'\b(10|[2-9]|jack|queen|king|ace|[jqka])\b',
    re.IGNORECASE
)


class CardCounter:
    def __init__(self, scan_interval=1.0, region=None):
        """
        Args:
            scan_interval: seconds between screen captures
            region: dict with top, left, width, height for mss, or None for full screen
        """
        self.scan_interval = scan_interval
        self.region = region
        self.running_count = 0
        self.cards_seen = 0
        self.history = deque(maxlen=100)  # last 100 detected cards
        self.last_detected = set()  # avoid double-counting same frame
        self.running = False

    def capture_screen(self):
        """Capture the screen (or region) and return as a numpy array."""
        with mss.mss() as sct:
            if self.region:
                monitor = self.region
            else:
                monitor = sct.monitors[1]  # primary monitor

            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
            # mss returns BGRA, convert to BGR for OpenCV
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            return img

    def preprocess_image(self, img):
        """Preprocess image for better OCR accuracy."""
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Increase contrast
        gray = cv2.convertScaleAbs(gray, alpha=1.5, beta=0)

        # Threshold to get black text on white background
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

        # Optional: scale up for better OCR on small text
        scale_factor = 2
        height, width = thresh.shape
        thresh = cv2.resize(thresh, (width * scale_factor, height * scale_factor),
                            interpolation=cv2.INTER_CUBIC)

        return thresh

    def extract_cards(self, img):
        """Run OCR and extract card values from the image."""
        processed = self.preprocess_image(img)

        # Run Tesseract OCR
        text = pytesseract.image_to_string(
            processed,
            config='--psm 6'  # assume uniform block of text
        )

        # Find all card-value matches
        matches = CARD_PATTERN.findall(text.lower())
        return matches

    def calculate_value(self, card_str):
        """Get the Hi-Lo value for a card string."""
        card_str = card_str.lower().strip()
        return CARD_VALUES.get(card_str, None)

    def process_frame(self):
        """Capture one frame, extract cards, update count."""
        img = self.capture_screen()
        cards = self.extract_cards(img)

        # Convert to a set to deduplicate within a single frame
        current_cards = set(cards)

        # Only count cards that weren't in the previous frame
        # This prevents counting the same static card repeatedly
        new_cards = current_cards - self.last_detected

        for card in new_cards:
            value = self.calculate_value(card)
            if value is not None:
                self.running_count += value
                self.cards_seen += 1
                self.history.append((card, value, time.strftime('%H:%M:%S')))

        self.last_detected = current_cards
        return new_cards

    def display_status(self, new_cards):
        """Print current status to console."""
        # Clear line and print status
        status = (
            f"\r[Running Count: {self.running_count:+d}] "
            f"| Cards Seen: {self.cards_seen} "
            f"| True Count: {self.running_count / max(1, self.cards_seen // 52 + 1):+.1f} "
        )
        if new_cards:
            status += f"| New: {', '.join(new_cards)}"

        sys.stdout.write('\033[K')  # clear line
        sys.stdout.write(status)
        sys.stdout.flush()

    def run(self):
        """Main loop - continuously monitor screen."""
        self.running = True
        print("=" * 60)
        print("  CARD COUNTER - Hi-Lo System")
        print("=" * 60)
        print(f"  Scanning every {self.scan_interval}s")
        print(f"  Region: {'Full Screen' if not self.region else 'Custom'}")
        print("  Press Ctrl+C to stop")
        print("=" * 60)
        print()

        try:
            while self.running:
                new_cards = self.process_frame()
                self.display_status(new_cards)
                time.sleep(self.scan_interval)
        except KeyboardInterrupt:
            print("\n\n" + "=" * 60)
            print("  SESSION SUMMARY")
            print("=" * 60)
            print(f"  Final Running Count: {self.running_count:+d}")
            print(f"  Total Cards Seen:    {self.cards_seen}")
            print(f"  True Count:          "
                  f"{self.running_count / max(1, self.cards_seen // 52 + 1):+.1f}")
            print()
            if self.history:
                print("  Last 10 cards detected:")
                for card, value, timestamp in list(self.history)[-10:]:
                    print(f"    [{timestamp}] {card:>5} -> {value:+d}")
            print("=" * 60)


def select_region():
    """Let the user select a screen region by drawing a rectangle."""
    print("Capturing screen for region selection...")
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        screenshot = sct.grab(monitor)
        img = np.array(screenshot)
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    # Resize for selection if screen is very large
    h, w = img.shape[:2]
    scale = min(1.0, 1920 / w)
    display_img = cv2.resize(img, (int(w * scale), int(h * scale)))

    print("Draw a rectangle around the area to monitor, then press ENTER.")
    print("Press 'c' to cancel and use full screen.")

    roi = cv2.selectROI("Select Region (ENTER to confirm, C to cancel)",
                        display_img, fromCenter=False)
    cv2.destroyAllWindows()

    if roi == (0, 0, 0, 0):
        print("No region selected, using full screen.")
        return None

    # Scale back to actual screen coordinates
    x, y, w, h = roi
    region = {
        'left': int(x / scale),
        'top': int(y / scale),
        'width': int(w / scale),
        'height': int(h / scale),
    }
    print(f"Selected region: {region}")
    return region


def main():
    # Check if Tesseract is available
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        print("ERROR: Tesseract OCR is not installed or not in PATH.")
        print()
        print("Install Tesseract:")
        print("  Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        print("  macOS:   brew install tesseract")
        print("  Linux:   sudo apt install tesseract-ocr")
        print()
        print("After installing, make sure 'tesseract' is in your PATH,")
        print("or set pytesseract.pytesseract.tesseract_cmd to the full path.")
        sys.exit(1)

    region = None
    scan_interval = 1.0

    # Parse arguments
    if '--region' in sys.argv:
        region = select_region()

    if '--interval' in sys.argv:
        idx = sys.argv.index('--interval')
        if idx + 1 < len(sys.argv):
            scan_interval = float(sys.argv[idx + 1])

    counter = CardCounter(scan_interval=scan_interval, region=region)
    counter.run()


if __name__ == '__main__':
    main()
