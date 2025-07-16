import subprocess
import tempfile
from PIL import Image

def high_quality_screenshot(x, y, width, height):
    # Create temporary file
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        tmp_path = tmp.name
    
    # Use native macOS screencapture command
    subprocess.run([
        'screencapture', 
        '-x',  # No sound
        '-R', f'{x},{y},{width},{height}',  # Region
        tmp_path
    ])
    
    # Load with PIL
    screenshot = Image.open(tmp_path)
    screenshot.save("one.png")
    return screenshot

# Usage
screenshot = high_quality_screenshot(14, 162, 753-14, 853-162)