import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import os
from collections import defaultdict
import time

class OCRTester:
    def __init__(self, image_path):
        self.image_path = image_path
        self.original_image = cv2.imread(image_path)
        self.results = []
        
    def apply_gaussian_blur(self, image, kernel_size=5):
        """Apply Gaussian blur to reduce noise"""
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
    
    def apply_median_blur(self, image, kernel_size=5):
        """Apply median blur to reduce noise"""
        return cv2.medianBlur(image, kernel_size)
    
    def apply_bilateral_filter(self, image):
        """Apply bilateral filter to reduce noise while preserving edges"""
        return cv2.bilateralFilter(image, 9, 75, 75)
    
    def apply_morphological_operations(self, image, operation='close'):
        """Apply morphological operations"""
        kernel = np.ones((3,3), np.uint8)
        if operation == 'close':
            return cv2.morphologyEx(image, cv2.MORPH_CLOSE, kernel)
        elif operation == 'open':
            return cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel)
        elif operation == 'erode':
            return cv2.erode(image, kernel, iterations=1)
        elif operation == 'dilate':
            return cv2.dilate(image, kernel, iterations=1)
        return image
    
    def apply_histogram_equalization(self, image):
        """Apply histogram equalization to improve contrast"""
        if len(image.shape) == 3:
            # Convert to grayscale first
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            return cv2.equalizeHist(gray)
        return cv2.equalizeHist(image)
    
    def apply_clahe(self, image):
        """Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        return clahe.apply(gray)
    
    def apply_sharpening(self, image):
        """Apply sharpening filter"""
        pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        return np.array(pil_image.filter(ImageFilter.SHARPEN))
    
    def apply_unsharp_mask(self, image):
        """Apply unsharp masking"""
        pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        return np.array(pil_image.filter(ImageFilter.UnsharpMask()))
    
    def adjust_contrast_brightness(self, image, alpha=1.0, beta=0):
        """Adjust contrast and brightness"""
        return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)
    
    def apply_gamma_correction(self, image, gamma=1.0):
        """Apply gamma correction"""
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        return cv2.LUT(image, table)
    
    def resize_image(self, image, scale_factor):
        """Resize image by scale factor"""
        height, width = image.shape[:2]
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)
        return cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
    
    def apply_binary_threshold(self, image, threshold):
        """Apply binary threshold"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
        return binary
    
    def apply_adaptive_threshold(self, image, method='mean'):
        """Apply adaptive threshold"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        if method == 'mean':
            return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2)
        else:
            return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
    
    def apply_otsu_threshold(self, image):
        """Apply Otsu's threshold"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary
    
    def perform_ocr(self, image, config=''):
        """Perform OCR on image"""
        try:
            # Convert to PIL Image for pytesseract
            if len(image.shape) == 3:
                pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            else:
                pil_image = Image.fromarray(image)
            
            # Try different OCR configurations
            configs = [
                '--oem 3 --psm 6',  # Default
                '--oem 3 --psm 7',  # Single text line
                '--oem 3 --psm 8',  # Single word
                '--oem 3 --psm 13', # Raw line
                '--oem 3 --psm 4',  # Single column
                '--oem 3 --psm 3',  # Fully automatic
            ]
            
            best_text = ""
            for conf in configs:
                try:
                    text = pytesseract.image_to_string(pil_image, config=conf)
                    if len(text.strip()) > len(best_text.strip()):
                        best_text = text
                except:
                    continue
            
            return best_text.strip()
        except Exception as e:
            return ""
    
    def run_comprehensive_test(self):
        """Run comprehensive OCR test with all combinations"""
        print("Starting comprehensive OCR testing...")
        print(f"Testing image: {self.image_path}")
        
        # Enhancement methods
        enhancement_methods = [
            ("original", lambda img: img),
            ("gaussian_blur", lambda img: self.apply_gaussian_blur(img)),
            ("median_blur", lambda img: self.apply_median_blur(img)),
            ("bilateral_filter", lambda img: self.apply_bilateral_filter(img)),
            ("histogram_eq", lambda img: self.apply_histogram_equalization(img)),
            ("clahe", lambda img: self.apply_clahe(img)),
            ("sharpening", lambda img: self.apply_sharpening(img)),
            ("contrast_high", lambda img: self.adjust_contrast_brightness(img, alpha=1.5, beta=0)),
            ("contrast_low", lambda img: self.adjust_contrast_brightness(img, alpha=0.7, beta=0)),
            ("brightness_high", lambda img: self.adjust_contrast_brightness(img, alpha=1.0, beta=30)),
            ("brightness_low", lambda img: self.adjust_contrast_brightness(img, alpha=1.0, beta=-30)),
            ("gamma_high", lambda img: self.apply_gamma_correction(img, gamma=1.5)),
            ("gamma_low", lambda img: self.apply_gamma_correction(img, gamma=0.7)),
            ("morph_close", lambda img: self.apply_morphological_operations(img, 'close')),
            ("morph_open", lambda img: self.apply_morphological_operations(img, 'open')),
            ("adaptive_mean", lambda img: self.apply_adaptive_threshold(img, 'mean')),
            ("adaptive_gaussian", lambda img: self.apply_adaptive_threshold(img, 'gaussian')),
            ("otsu", lambda img: self.apply_otsu_threshold(img)),
        ]
        
        # Scale factors
        scale_factors = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0]
        
        # Binary thresholds (70 to 180 by increments of 2)
        binary_thresholds = list(range(70, 181, 10))
        
        total_tests = len(enhancement_methods) * len(scale_factors) * (len(binary_thresholds) + 1)  # +1 for no binary threshold
        current_test = 0
        
        print(f"Total tests to run: {total_tests}")
        
        for enhancement_name, enhancement_func in enhancement_methods:
            try:
                # Apply enhancement
                enhanced_image = enhancement_func(self.original_image.copy())
                
                for scale_factor in scale_factors:
                    # Apply scaling
                    scaled_image = self.resize_image(enhanced_image, scale_factor)
                    
                    # Test without binary threshold
                    current_test += 1
                    if current_test % 100 == 0:
                        print(f"Progress: {current_test}/{total_tests} ({current_test/total_tests*100:.1f}%)")
                    
                    ocr_text = self.perform_ocr(scaled_image)
                    if ocr_text:
                        self.results.append({
                            'enhancement': enhancement_name,
                            'scale_factor': scale_factor,
                            'binary_threshold': None,
                            'text': ocr_text,
                            'text_length': len(ocr_text),
                            'word_count': len(ocr_text.split())
                        })
                    
                    # Test with binary thresholds
                    for threshold in binary_thresholds:
                        current_test += 1
                        if current_test % 100 == 0:
                            print(f"Progress: {current_test}/{total_tests} ({current_test/total_tests*100:.1f}%)")
                        
                        try:
                            binary_image = self.apply_binary_threshold(scaled_image, threshold)
                            ocr_text = self.perform_ocr(binary_image)
                            
                            if ocr_text:
                                self.results.append({
                                    'enhancement': enhancement_name,
                                    'scale_factor': scale_factor,
                                    'binary_threshold': threshold,
                                    'text': ocr_text,
                                    'text_length': len(ocr_text),
                                    'word_count': len(ocr_text.split())
                                })
                        except Exception as e:
                            continue
                            
            except Exception as e:
                print(f"Error with enhancement {enhancement_name}: {e}")
                continue
        
        print(f"Testing complete! Total successful OCR results: {len(self.results)}")
        
    def get_rankings(self):
        """Get rankings of OCR results by text length"""
        if not self.results:
            print("No OCR results to rank!")
            return
        
        # Sort by text length (descending)
        ranked_results = sorted(self.results, key=lambda x: x['text_length'], reverse=True)
        
        print("\n" + "="*80)
        print("TOP 20 OCR RESULTS RANKED BY TEXT LENGTH")
        print("="*80)
        
        for i, result in enumerate(ranked_results[:20], 1):
            print(f"\nRank {i}:")
            print(f"  Enhancement: {result['enhancement']}")
            print(f"  Scale Factor: {result['scale_factor']}")
            print(f"  Binary Threshold: {result['binary_threshold']}")
            print(f"  Text Length: {result['text_length']} characters")
            print(f"  Word Count: {result['word_count']} words")
            print(f"  Text Preview: {result['text'][:200]}{'...' if len(result['text']) > 200 else ''}")
            print("-" * 40)
        
        # Additional statistics
        print("\n" + "="*80)
        print("STATISTICS")
        print("="*80)
        
        if ranked_results:
            print(f"Best result length: {ranked_results[0]['text_length']} characters")
            print(f"Average result length: {sum(r['text_length'] for r in ranked_results) / len(ranked_results):.1f} characters")
            print(f"Total unique results: {len(ranked_results)}")
            
            # Best enhancement methods
            enhancement_stats = defaultdict(list)
            for result in ranked_results:
                enhancement_stats[result['enhancement']].append(result['text_length'])
            
            print(f"\nBest enhancement methods (by average length):")
            for enhancement, lengths in sorted(enhancement_stats.items(), 
                                             key=lambda x: sum(x[1])/len(x[1]), reverse=True)[:10]:
                avg_length = sum(lengths) / len(lengths)
                print(f"  {enhancement}: {avg_length:.1f} avg chars ({len(lengths)} results)")
        
        return ranked_results

def main():
    image_path = "test.png"
    
    # Check if image exists
    if not os.path.exists(image_path):
        print(f"Error: Image file '{image_path}' not found!")
        print("Please make sure 'test.png' exists in the current directory.")
        return
    
    # Initialize OCR tester
    ocr_tester = OCRTester(image_path)
    
    # Run comprehensive test
    start_time = time.time()
    ocr_tester.run_comprehensive_test()
    end_time = time.time()
    
    print(f"\nTotal testing time: {end_time - start_time:.2f} seconds")
    
    # Get and display rankings
    ranked_results = ocr_tester.get_rankings()
    
    # Save results to file
    if ranked_results:
        with open("ocr_results.txt", "w", encoding="utf-8") as f:
            f.write("OCR COMPREHENSIVE TEST RESULTS\n")
            f.write("="*50 + "\n\n")
            
            for i, result in enumerate(ranked_results, 1):
                f.write(f"Rank {i}:\n")
                f.write(f"  Enhancement: {result['enhancement']}\n")
                f.write(f"  Scale Factor: {result['scale_factor']}\n")
                f.write(f"  Binary Threshold: {result['binary_threshold']}\n")
                f.write(f"  Text Length: {result['text_length']} characters\n")
                f.write(f"  Word Count: {result['word_count']} words\n")
                f.write(f"  Full Text:\n{result['text']}\n")
                f.write("-" * 50 + "\n\n")
        
        print(f"\nDetailed results saved to 'ocr_results.txt'")

if __name__ == "__main__":
    main()