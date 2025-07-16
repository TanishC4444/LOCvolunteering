import cv2
import numpy as np
import pytesseract
import re
from autocorrect import Speller

def enhance_image(image_path, output_path="enhanced_image.png"):
    """Load, enhance, and save image"""
    # Load image
    image = cv2.imread(image_path)
    if image is None:
        print(f"Error: Could not load image from {image_path}")
        return None
    
    # Convert to RGB then grayscale
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    
    # Adaptive thresholding
    thresh = cv2.adaptiveThreshold(
        gray, 255, 
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    # Scale up 2x
    height, width = thresh.shape
    scaled = cv2.resize(thresh, (width * 2, height * 2), interpolation=cv2.INTER_CUBIC)
    
    # Final binary threshold
    _, final = cv2.threshold(scaled, 170, 255, cv2.THRESH_BINARY)
    
    # Remove noise (black dots)
    # Method 1: Morphological opening (removes small black dots)
    kernel = np.ones((2,2), np.uint8)
    final = cv2.morphologyEx(final, cv2.MORPH_OPEN, kernel)
    
    # Method 2: Median blur (removes salt-and-pepper noise)
    final = cv2.medianBlur(final, 3)
    
    # Method 3: Close small gaps in text
    kernel2 = np.ones((1,1), np.uint8)
    final = cv2.morphologyEx(final, cv2.MORPH_CLOSE, kernel2)
    
    # Save enhanced image
    cv2.imwrite(output_path, final)
    print(f"Enhanced image saved as: {output_path}")
    
    # Read text from enhanced image
    try:
        text = pytesseract.image_to_string(final)
        
        # Clean the text - remove special characters
        # Keep only letters, numbers, and spaces
        cleaned_text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        
        # Remove extra whitespace
        cleaned_text = ' '.join(cleaned_text.split())
        
        # Autocorrect misspellings
        spell = Speller(lang='en')
        corrected_text = spell(cleaned_text)
        
        print(f"\nOriginal text found:")
        print("=" * 40)
        print(text.strip() if text.strip() else "No text detected")
        print("=" * 40)
        
        print(f"\nCleaned text (no special chars):")
        print("=" * 40)
        print(cleaned_text if cleaned_text else "No text detected")
        print("=" * 40)
        
        print(f"\nCorrected text (fixed misspellings):")
        print("=" * 40)
        print(corrected_text if corrected_text else "No text detected")
        print("=" * 40)
        
    except Exception as e:
        print(f"OCR error: {e}")
        print("Make sure libraries are installed:")
        print("pip install pytesseract autocorrect")
    
    return final

# Test the enhancement
if __name__ == "__main__":
    # Change "test.png" to your image path
    enhanced = enhance_image("test.png")
    
    if enhanced is not None:
        print(f"Enhancement complete! Image shape: {enhanced.shape}")
    else:
        print("Please make sure 'test.png' exists or change the filename")