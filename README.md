# Card Counter - Hi-Lo Screen Monitor

Monitors your screen for card values using OCR and maintains a running count using the Hi-Lo card counting system.

## Hi-Lo System

| Cards         | Count Value |
|---------------|-------------|
| 2, 3, 4, 5, 6 | +1         |
| 7, 8, 9       | 0          |
| 10, J, Q, K, A | -1        |

## Prerequisites

1. **Python 3.8+**

2. **Tesseract OCR** must be installed on your system:
   - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
   - After installing, add Tesseract to your PATH or edit `card_counter.py` to set the path directly.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### Full screen monitoring
```bash
python card_counter.py
```

### Select a specific region to monitor
```bash
python card_counter.py --region
```

### Change scan interval (default 1 second)
```bash
python card_counter.py --interval 0.5
```

### Combine options
```bash
python card_counter.py --region --interval 0.5
```

## How It Works

1. Captures your screen (or selected region) at regular intervals
2. Preprocesses the image (grayscale, contrast, threshold) for better OCR
3. Runs Tesseract OCR to extract text
4. Searches for card values (2-10, J, Q, K, A, Jack, Queen, King, Ace)
5. Updates the running count based on Hi-Lo values
6. Only counts NEW cards that weren't in the previous frame (prevents double-counting)

## Output

While running, you'll see a live status line:
```
[Running Count: +3] | Cards Seen: 12 | True Count: +3.0 | New: 5, k
```

Press `Ctrl+C` to stop and see a session summary.

## Tips

- Use `--region` to focus on just the area where cards appear for better accuracy
- Smaller regions = faster scanning = less lag
- If OCR is missing cards, try adjusting the `scan_interval` to be shorter
- Works best with clear, readable card values on screen
