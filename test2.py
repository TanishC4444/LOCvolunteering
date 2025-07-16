import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchWindowException, WebDriverException
from selenium.common.exceptions import TimeoutException, ElementNotInteractableException, NoSuchElementException
import time
import re
import difflib
import pytesseract
from PIL import Image
import io
import base64
import requests
from textblob import TextBlob
import json
import os
from datetime import datetime
import pyautogui
import cv2
import numpy as np
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from collections import deque
import re
from autocorrect import Speller
import subprocess
import tempfile
import os

def clean_and_correct_text(text):
    """Clean text and apply autocorrect"""
    if not text or not text.strip():
        return ""
    
    # Remove special characters, keep only letters, numbers, spaces
    cleaned_text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    
    # Remove extra whitespace
    cleaned_text = ' '.join(cleaned_text.split())
    
    # Apply autocorrect
    try:
        spell = Speller(lang='en')
        corrected_text = spell(cleaned_text)
        return corrected_text
    except Exception as e:
        print(f"⚠️ Autocorrect failed: {e}")
        return cleaned_text

def preprocess_image_from_array(image_array):
    """Enhanced preprocessing with noise removal and text cleaning"""
    # Convert to grayscale if needed
    # if len(image_array.shape) == 3:
    #     gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    # else:
    #     gray = image_array

    image_rgb = cv2.cvtColor(image_array, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)

    # Apply adaptive threshold
    thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
    
    # Scale up 2x for better OCR
    height, width = thresh.shape
    scaled = cv2.resize(thresh, (width * 2, height * 2), interpolation=cv2.INTER_CUBIC)
    
    # Apply binary threshold
    _, final = cv2.threshold(scaled, 160, 255, cv2.THRESH_BINARY)
    
    # NOISE REMOVAL - Remove black dots and cleanup
    # Method 1: Morphological opening (removes small black dots)
    kernel = np.ones((2,2), np.uint8)
    final = cv2.morphologyEx(final, cv2.MORPH_OPEN, kernel)
    
    # Method 2: Median blur (removes salt-and-pepper noise)
    final = cv2.medianBlur(final, 3)
    
    # Method 3: Close small gaps in text
    kernel2 = np.ones((1,1), np.uint8)
    final = cv2.morphologyEx(final, cv2.MORPH_CLOSE, kernel2)
    
    return final

class WindowManager:
    """Handles window management and recovery"""
    
    def __init__(self, driver):
        self.driver = driver
        self.main_window = None
        self.setup_main_window()
    
    def setup_main_window(self):
        """Initialize main window reference"""
        try:
            self.main_window = self.driver.current_window_handle
        except (NoSuchWindowException, WebDriverException):
            self.recover_from_window_error()
    
    def recover_from_window_error(self):
        """Recover from window-related errors"""
        try:
            print("🔄 Recovering from window error...")
            windows = self.driver.window_handles
            
            if not windows:
                print("📝 No windows available, creating new window")
                self.driver.execute_script("window.open('about:blank', '_blank');")
                windows = self.driver.window_handles
            
            self.driver.switch_to.window(windows[0])
            self.main_window = windows[0]
            print(f"✅ Recovered to window: {self.main_window[:8]}...")
            return True
            
        except Exception as e:
            print(f"❌ Recovery failed: {e}")
            return False
    
    def ensure_main_window(self):
        """Ensure we have a valid main window"""
        try:
            if self.main_window:
                self.driver.switch_to.window(self.main_window)
            else:
                self.setup_main_window()
        except (NoSuchWindowException, WebDriverException):
            self.recover_from_window_error()
    
    def safe_close_tab(self, window_handle=None):
        """Safely close a tab with error handling"""
        try:
            if window_handle:
                self.driver.switch_to.window(window_handle)
            
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                print("✅ Tab closed successfully")
            else:
                print("⚠️ Not closing last window")
                
        except (NoSuchWindowException, WebDriverException) as e:
            print(f"⚠️ Error closing tab: {e}")
        finally:
            self.ensure_main_window()
    
    def safe_navigate(self, url):
        """Safely navigate to URL with error handling"""
        try:
            self.ensure_main_window()
            self.driver.get(url)
            return True
        except (NoSuchWindowException, WebDriverException) as e:
            print(f"⚠️ Navigation failed: {e}")
            if self.recover_from_window_error():
                try:
                    self.driver.get(url)
                    return True
                except:
                    return False
            return False

class OCRAnalyzer:
    """Handles OCR processing and analysis"""
    
    def __init__(self):
        self.ocr_stats = {
            'total_attempts': 0,
            'successful_extractions': 0,
            'failed_extractions': 0,
            'average_confidence': 0,
            'character_count': 0,
            'word_count': 0,
            'processing_times': []
        }
    def extract_text_with_confidence(self, image):
        """Extract text with confidence scores and text cleaning"""
        start_time = time.time()
        
        try:
            # Get detailed OCR data
            ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            # Extract text with confidence
            text_parts = []
            confidences = []
            
            for i in range(len(ocr_data['text'])):
                if int(ocr_data['conf'][i]) > 0:  # Only include confident text
                    text = ocr_data['text'][i].strip()
                    if text:
                        text_parts.append(text)
                        confidences.append(int(ocr_data['conf'][i]))
            
            # Combine text
            raw_text = ' '.join(text_parts)
            
            # APPLY TEXT CLEANING AND AUTOCORRECT
            cleaned_text = clean_and_correct_text(raw_text)
            
            # Calculate average confidence
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            # Processing time
            processing_time = time.time() - start_time
            
            # Update stats
            self.ocr_stats['total_attempts'] += 1
            self.ocr_stats['processing_times'].append(processing_time)
            
            if cleaned_text.strip():
                self.ocr_stats['successful_extractions'] += 1
                self.ocr_stats['character_count'] += len(cleaned_text)
                self.ocr_stats['word_count'] += len(cleaned_text.split())
                
                # Update average confidence
                total_confidence = (self.ocr_stats['average_confidence'] * 
                                (self.ocr_stats['successful_extractions'] - 1) + avg_confidence)
                self.ocr_stats['average_confidence'] = total_confidence / self.ocr_stats['successful_extractions']
            else:
                self.ocr_stats['failed_extractions'] += 1
            
            return {
                'text': cleaned_text,  # Return cleaned text
                'raw_text': raw_text,  # Keep original for comparison
                'confidence': avg_confidence,
                'processing_time': processing_time,
                'word_count': len(cleaned_text.split()),
                'character_count': len(cleaned_text),
                'individual_confidences': confidences
            }
            
        except Exception as e:
            print(f"❌ OCR extraction failed: {e}")
            self.ocr_stats['total_attempts'] += 1
            self.ocr_stats['failed_extractions'] += 1
            return {
                'text': '',
                'raw_text': '',
                'confidence': 0,
                'processing_time': time.time() - start_time,
                'word_count': 0,
                'character_count': 0,
                'individual_confidences': [],
                'error': str(e)
            }

    def print_ocr_analysis(self, ocr_result):
        """Print detailed OCR analysis with raw and cleaned text"""
        print("\n" + "="*60)
        print("📊 OCR ANALYSIS REPORT")
        print("="*60)
        
        print(f"📝 Extracted Text Length: {ocr_result['character_count']} characters")
        print(f"📝 Word Count: {ocr_result['word_count']} words")
        print(f"🎯 Average Confidence: {ocr_result['confidence']:.1f}%")
        print(f"⏱️ Processing Time: {ocr_result['processing_time']:.2f} seconds")
        
        if ocr_result['individual_confidences']:
            conf_dist = self.analyze_confidence_distribution(ocr_result['individual_confidences'])
            print(f"📈 Confidence Distribution:")
            print(f"   • High (80-100%): {conf_dist['high']} words")
            print(f"   • Medium (60-80%): {conf_dist['medium']} words")
            print(f"   • Low (0-60%): {conf_dist['low']} words")
        
        # Quality assessment
        quality = self.assess_ocr_quality(ocr_result)
        print(f"⭐ OCR Quality: {quality['rating']} - {quality['description']}")
        
        # Show raw text if available
        if 'raw_text' in ocr_result and ocr_result['raw_text']:
            print(f"\n📄 RAW EXTRACTED TEXT:")
            print("-" * 40)
            raw_preview = ocr_result['raw_text'][:200]
            if len(ocr_result['raw_text']) > 200:
                raw_preview += "..."
            print(raw_preview)
            print("-" * 40)
        
        # Show cleaned text
        if ocr_result['text']:
            print(f"\n📄 CLEANED & CORRECTED TEXT:")
            print("-" * 40)
            clean_preview = ocr_result['text'][:200]
            if len(ocr_result['text']) > 200:
                clean_preview += "..."
            print(clean_preview)
            print("-" * 40)
        
        if 'error' in ocr_result:
            print(f"❌ Error: {ocr_result['error']}")
        
        print("="*60)


    def analyze_confidence_distribution(self, confidences):
        """Analyze confidence score distribution"""
        high = sum(1 for c in confidences if c >= 80)
        medium = sum(1 for c in confidences if 60 <= c < 80)
        low = sum(1 for c in confidences if c < 60)
        
        return {'high': high, 'medium': medium, 'low': low}

    def assess_ocr_quality(self, ocr_result):
        """Assess overall OCR quality"""
        confidence = ocr_result['confidence']
        
        if confidence >= 85:
            return {'rating': 'EXCELLENT', 'description': 'High accuracy expected'}
        elif confidence >= 70:
            return {'rating': 'GOOD', 'description': 'Good accuracy, minor errors possible'}
        elif confidence >= 50:
            return {'rating': 'FAIR', 'description': 'Moderate accuracy, review recommended'}
        else:
            return {'rating': 'POOR', 'description': 'Low accuracy, manual verification needed'}

    def print_session_stats(self):
        """Print overall session statistics"""
        print("\n" + "="*60)
        print("📊 SESSION OCR STATISTICS")
        print("="*60)
        
        success_rate = (self.ocr_stats['successful_extractions'] / 
                    self.ocr_stats['total_attempts'] * 100) if self.ocr_stats['total_attempts'] > 0 else 0
        
        avg_processing_time = (sum(self.ocr_stats['processing_times']) / 
                            len(self.ocr_stats['processing_times'])) if self.ocr_stats['processing_times'] else 0
        
        print(f"🎯 Success Rate: {success_rate:.1f}%")
        print(f"📊 Total Attempts: {self.ocr_stats['total_attempts']}")
        print(f"✅ Successful: {self.ocr_stats['successful_extractions']}")
        print(f"❌ Failed: {self.ocr_stats['failed_extractions']}")
        print(f"⭐ Average Confidence: {self.ocr_stats['average_confidence']:.1f}%")
        print(f"📝 Total Characters: {self.ocr_stats['character_count']}")
        print(f"📝 Total Words: {self.ocr_stats['word_count']}")
        print(f"⏱️ Average Processing Time: {avg_processing_time:.2f}s")
        print("="*60)
    
class RateLimiter:
    """Rate limiter to control review frequency"""
    
    def __init__(self, max_reviews=4, time_window=60):
        self.max_reviews = max_reviews
        self.time_window = time_window  # seconds
        self.review_times = deque()
        
    def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        current_time = datetime.now()
        
        # Remove old entries outside the time window
        while self.review_times and (current_time - self.review_times[0]).total_seconds() > self.time_window:
            self.review_times.popleft()
        
        # Check if we need to wait
        if len(self.review_times) >= self.max_reviews:
            # Calculate wait time
            oldest_review = self.review_times[0]
            wait_time = self.time_window - (current_time - oldest_review).total_seconds()
            
            if wait_time > 0:
                print(f"⏳ Rate limit reached. Waiting {wait_time:.1f} seconds...")
                time.sleep(wait_time)
        
        # Record this review attempt
        self.review_times.append(current_time)
        
    def get_reviews_in_window(self):
        """Get number of reviews in current time window"""
        current_time = datetime.now()
        
        # Remove old entries
        while self.review_times and (current_time - self.review_times[0]).total_seconds() > self.time_window:
            self.review_times.popleft()
            
        return len(self.review_times)


    def extract_text_with_confidence(self, image):
        """Extract text with confidence scores"""
        start_time = time.time()
        
        try:
            # Get detailed OCR data
            ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            # Extract text with confidence
            text_parts = []
            confidences = []
            
            for i in range(len(ocr_data['text'])):
                if int(ocr_data['conf'][i]) > 0:  # Only include confident text
                    text = ocr_data['text'][i].strip()
                    if text:
                        text_parts.append(text)
                        confidences.append(int(ocr_data['conf'][i]))
            
            # Combine text
            full_text = ' '.join(text_parts)
            
            # Calculate average confidence
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            # Processing time
            processing_time = time.time() - start_time
            
            # Update stats
            self.ocr_stats['total_attempts'] += 1
            self.ocr_stats['processing_times'].append(processing_time)
            
            if full_text.strip():
                self.ocr_stats['successful_extractions'] += 1
                self.ocr_stats['character_count'] += len(full_text)
                self.ocr_stats['word_count'] += len(full_text.split())
                
                # Update average confidence
                total_confidence = (self.ocr_stats['average_confidence'] * 
                                  (self.ocr_stats['successful_extractions'] - 1) + avg_confidence)
                self.ocr_stats['average_confidence'] = total_confidence / self.ocr_stats['successful_extractions']
            else:
                self.ocr_stats['failed_extractions'] += 1
            
            return {
                'text': full_text,
                'confidence': avg_confidence,
                'processing_time': processing_time,
                'word_count': len(full_text.split()),
                'character_count': len(full_text),
                'individual_confidences': confidences
            }
            
        except Exception as e:
            print(f"❌ OCR extraction failed: {e}")
            self.ocr_stats['total_attempts'] += 1
            self.ocr_stats['failed_extractions'] += 1
            return {
                'text': '',
                'confidence': 0,
                'processing_time': time.time() - start_time,
                'word_count': 0,
                'character_count': 0,
                'individual_confidences': [],
                'error': str(e)
            }
    
    def print_ocr_analysis(self, ocr_result):
        """Print detailed OCR analysis"""
        print("\n" + "="*60)
        print("📊 OCR ANALYSIS REPORT")
        print("="*60)
        
        print(f"📝 Extracted Text Length: {ocr_result['character_count']} characters")
        print(f"📝 Word Count: {ocr_result['word_count']} words")
        print(f"🎯 Average Confidence: {ocr_result['confidence']:.1f}%")
        print(f"⏱️ Processing Time: {ocr_result['processing_time']:.2f} seconds")
        
        if ocr_result['individual_confidences']:
            conf_dist = self.analyze_confidence_distribution(ocr_result['individual_confidences'])
            print(f"📈 Confidence Distribution:")
            print(f"   • High (80-100%): {conf_dist['high']} words")
            print(f"   • Medium (60-80%): {conf_dist['medium']} words")
            print(f"   • Low (0-60%): {conf_dist['low']} words")
        
        # Quality assessment
        quality = self.assess_ocr_quality(ocr_result)
        print(f"⭐ OCR Quality: {quality['rating']} - {quality['description']}")
        
        if ocr_result['text']:
            print(f"\n📄 EXTRACTED TEXT:")
            print("-" * 40)
            # Show first 200 characters
            preview = ocr_result['text'][:200]
            if len(ocr_result['text']) > 200:
                preview += "..."
            print(preview)
            print("-" * 40)
        
        if 'error' in ocr_result:
            print(f"❌ Error: {ocr_result['error']}")
        
        print("="*60)
    
    def analyze_confidence_distribution(self, confidences):
        """Analyze confidence score distribution"""
        high = sum(1 for c in confidences if c >= 80)
        medium = sum(1 for c in confidences if 60 <= c < 80)
        low = sum(1 for c in confidences if c < 60)
        
        return {'high': high, 'medium': medium, 'low': low}
    
    def assess_ocr_quality(self, ocr_result):
        """Assess overall OCR quality"""
        confidence = ocr_result['confidence']
        
        if confidence >= 85:
            return {'rating': 'EXCELLENT', 'description': 'High accuracy expected'}
        elif confidence >= 70:
            return {'rating': 'GOOD', 'description': 'Good accuracy, minor errors possible'}
        elif confidence >= 50:
            return {'rating': 'FAIR', 'description': 'Moderate accuracy, review recommended'}
        else:
            return {'rating': 'POOR', 'description': 'Low accuracy, manual verification needed'}
    
    def print_session_stats(self):
        """Print overall session statistics"""
        print("\n" + "="*60)
        print("📊 SESSION OCR STATISTICS")
        print("="*60)
        
        success_rate = (self.ocr_stats['successful_extractions'] / 
                       self.ocr_stats['total_attempts'] * 100) if self.ocr_stats['total_attempts'] > 0 else 0
        
        avg_processing_time = (sum(self.ocr_stats['processing_times']) / 
                              len(self.ocr_stats['processing_times'])) if self.ocr_stats['processing_times'] else 0
        
        print(f"🎯 Success Rate: {success_rate:.1f}%")
        print(f"📊 Total Attempts: {self.ocr_stats['total_attempts']}")
        print(f"✅ Successful: {self.ocr_stats['successful_extractions']}")
        print(f"❌ Failed: {self.ocr_stats['failed_extractions']}")
        print(f"⭐ Average Confidence: {self.ocr_stats['average_confidence']:.1f}%")
        print(f"📝 Total Characters: {self.ocr_stats['character_count']}")
        print(f"📝 Total Words: {self.ocr_stats['word_count']}")
        print(f"⏱️ Average Processing Time: {avg_processing_time:.2f}s")
        print("="*60)

class SessionManager:
    """Handles session management and logging"""
    
    def __init__(self):
        self.session_start = datetime.now()
        self.processed_count = 0
        self.approved_count = 0
        self.rejected_count = 0
        self.error_count = 0
        self.log_file = f"loc_review_session_{self.session_start.strftime('%Y%m%d_%H%M%S')}.log"
        # Add detailed comparison log
        self.comparison_log_file = f"loc_comparison_details_{self.session_start.strftime('%Y%m%d_%H%M%S')}.json"
        self.comparisons = []
        self.filled_count = 0
    
    def log_detailed_comparison(self, transcribed_text, ocr_text, similarity, confidence, action_taken=""):
        """Log detailed comparison with full text content"""
        timestamp = datetime.now().isoformat()
        comparison_data = {
            "timestamp": timestamp,
            "transcribed_text_full": transcribed_text,  # Full text
            "ocr_text_full": ocr_text,                  # Full text
            "transcribed_preview": transcribed_text[:100] + "..." if len(transcribed_text) > 100 else transcribed_text,
            "ocr_preview": ocr_text[:100] + "..." if len(ocr_text) > 100 else ocr_text,
            "similarity": similarity,
            "confidence": confidence,
            "transcribed_length": len(transcribed_text),
            "ocr_length": len(ocr_text),
            "decision": "APPROVED" if similarity > 0.05 else "REJECTED",
            "action_taken": action_taken
        }
        
        self.comparisons.append(comparison_data)
        
        # Save to JSON file
        try:
            with open(self.comparison_log_file, 'w', encoding='utf-8') as f:
                json.dump(self.comparisons, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Failed to write comparison log: {e}")
        
        # Enhanced console logging
        print(f"\n{'='*80}")
        print(f"🔍 TEXT COMPARISON ANALYSIS")
        print(f"{'='*80}")
        print(f"📅 Timestamp: {timestamp}")
        print(f"📊 Similarity: {similarity:.2%}")
        print(f"🎯 OCR Confidence: {confidence:.1f}%")
        print(f"📝 Transcribed Length: {len(transcribed_text)} characters")
        print(f"📝 OCR Length: {len(ocr_text)} characters")
        print(f"✅ Decision: {comparison_data['decision']}")
        if action_taken:
            print(f"🔧 Action: {action_taken}")
        
        print(f"\n📄 TRANSCRIBED TEXT (Original):")
        print(f"{'-'*50}")
        print(transcribed_text)
        print(f"{'-'*50}")
        
        print(f"\n📄 OCR EXTRACTED TEXT:")
        print(f"{'-'*50}")
        print(ocr_text)
        print(f"{'-'*50}")
        
        # Show text differences if both have content
        if transcribed_text.strip() and ocr_text.strip():
            print(f"\n🔍 TEXT DIFFERENCES:")
            print(f"{'-'*50}")
            import difflib
            diff = list(difflib.unified_diff(
                transcribed_text.splitlines(keepends=True),
                ocr_text.splitlines(keepends=True),
                fromfile='Original_Transcribed',
                tofile='OCR_Extracted',
                lineterm=''
            ))
            for line in diff[:20]:  # Show first 20 lines of diff
                print(line.rstrip())
            if len(diff) > 20:
                print(f"... ({len(diff)-20} more difference lines)")
            print(f"{'-'*50}")
        
        print(f"{'='*80}")
        
        # Also log to main log file with summary
        self.log_action("DETAILED_COMPARISON", 
                    f"Similarity: {similarity:.2%}, Confidence: {confidence:.1f}%, "
                    f"Original: {len(transcribed_text)} chars, OCR: {len(ocr_text)} chars, "
                    f"Decision: {comparison_data['decision']}")

    def log_ocr_extraction_details(self, ocr_result):
        """Log complete OCR extraction details"""
        timestamp = datetime.now().isoformat()
        
        print(f"\n{'='*80}")
        print(f"📊 COMPLETE OCR EXTRACTION LOG")
        print(f"{'='*80}")
        print(f"📅 Timestamp: {timestamp}")
        print(f"🎯 Confidence: {ocr_result['confidence']:.1f}%")
        print(f"📝 Character Count: {ocr_result['character_count']}")
        print(f"📝 Word Count: {ocr_result['word_count']}")
        print(f"⏱️ Processing Time: {ocr_result['processing_time']:.2f}s")
        
        if 'preprocessing' in ocr_result:
            print(f"🔧 Preprocessing: {ocr_result['preprocessing']}")
        
        print(f"\n📄 COMPLETE EXTRACTED TEXT:")
        print(f"{'-'*60}")
        print(ocr_result['text'])
        print(f"{'-'*60}")
        
        if 'error' in ocr_result:
            print(f"❌ Error: {ocr_result['error']}")
        
        print(f"{'='*80}")
        
        # Log to file
        self.log_action("OCR_EXTRACTION_COMPLETE", 
                    f"Confidence: {ocr_result['confidence']:.1f}%, "
                    f"Characters: {ocr_result['character_count']}, "
                    f"Words: {ocr_result['word_count']}")
        



    def log_action(self, action, details=""):
        """Log an action to file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {action}: {details}"
        
        # Print to console
        print(log_entry)
        
        # Write to file
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry + "\n")
        except Exception as e:
            print(f"⚠️ Failed to write to log file: {e}")
    
    def log_filled_textarea(self, text_length):
        """Log filled textarea action"""
        self.log_action("FILLED_TEXTAREA", f"Filled empty textarea with {text_length} characters")
        self.increment_filled()

    def increment_filled(self):
        self.filled_count += 1

    def increment_processed(self):
        self.processed_count += 1
    
    def increment_approved(self):
        self.approved_count += 1
    
    def increment_rejected(self):
        self.rejected_count += 1
    
    def increment_error(self):
        self.error_count += 1
    
    def print_session_summary(self):
        """Enhanced session summary with filled textarea statistics"""
        duration = datetime.now() - self.session_start
        
        print("\n" + "="*60)
        print("📊 ENHANCED SESSION SUMMARY")
        print("="*60)
        print(f"⏱️ Duration: {duration}")
        print(f"📝 Total Processed: {self.processed_count}")
        print(f"✅ Approved: {self.approved_count}")
        print(f"❌ Rejected: {self.rejected_count}")
        print(f"✏️ Filled Empty: {self.filled_count}")  # Add this line
        print(f"⚠️ Errors: {self.error_count}")
        
        if self.processed_count > 0:
            approval_rate = (self.approved_count / self.processed_count) * 100
            fill_rate = (self.filled_count / self.processed_count) * 100  # Add this line
            print(f"🎯 Approval Rate: {approval_rate:.1f}%")
            print(f"✏️ Fill Rate: {fill_rate:.1f}%")  # Add this line
            
            print(f"📄 Main Log: {self.log_file}")
            print(f"📊 Comparison Log: {self.comparison_log_file}")
            print(f"🖼️ Images Saved: {self.processed_count * 5} files in 'saved_images/' folder")
        
        # Comparison statistics
        if self.comparisons:
            similarities = [c['similarity'] for c in self.comparisons]
            confidences = [c['confidence'] for c in self.comparisons]
            
            print(f"\n📈 COMPARISON STATISTICS:")
            print(f"📊 Average Similarity: {sum(similarities)/len(similarities):.2%}")
            print(f"📊 Average Confidence: {sum(confidences)/len(confidences):.1f}%")
            print(f"📊 Max Similarity: {max(similarities):.2%}")
            print(f"📊 Min Similarity: {min(similarities):.2%}")
            print(f"📊 Max Confidence: {max(confidences):.1f}%")
            print(f"📊 Min Confidence: {min(confidences):.1f}%")
        
        print("="*60)

# Global instances
window_manager = None
ocr_analyzer = OCRAnalyzer()
session_manager = SessionManager()
rate_limiter = None  # Add this line


def extract_ocr_text_simplified():
    """
    Enhanced OCR extraction with better preprocessing
    """
    global ocr_analyzer, session_manager
    
    try:
        print("📸 Taking screenshot with pyautogui...")
        session_manager.log_action("OCR_EXTRACT", "Starting enhanced OCR extraction")
        
        # Take screenshot of specified region
        time.sleep(3)
        # Create temporary file for native screenshot
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            tmp_path = tmp.name

        # Use native macOS screencapture command
        subprocess.run([
            'screencapture', 
            '-x',  # No sound
            '-R', f'{14},{162},{753-14},{853-162}',  # Region: x,y,width,height
            tmp_path
        ])

        # Load the high-quality screenshot
        screenshot = Image.open(tmp_path)

        # Clean up temp file
        os.unlink(tmp_path)

        # Generate unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        # Convert to numpy array for processing
        screenshot_np = np.array(screenshot)
        
        # Save original screenshot
        #original_filename = f"ocr_screenshot_{timestamp}_original.png"
        #screenshot.save(original_filename)
        
        # Apply enhanced preprocessing
        print("🔧 Applying enhanced preprocessing...")
        preprocessed_image = preprocess_image_from_array(screenshot_np)
        
        # Convert back to PIL Image
        pil_image = Image.fromarray(preprocessed_image)
        
        # Save preprocessed image
        preprocessed_filename = f"ocr_screenshot_{timestamp}_preprocessed.png"
        #pil_image.save(preprocessed_filename)
        
        # Extract text with confidence analysis
        print("🔍 Extracting text with enhanced preprocessing...")
        ocr_result = ocr_analyzer.extract_text_with_confidence(pil_image)
        ocr_result['preprocessing'] = 'enhanced'
        
        print(f"📊 Enhanced OCR: {ocr_result['character_count']} characters, {ocr_result['confidence']:.1f}% confidence")
        
        # Also try the original multi-threshold approach as fallback
        print("🔄 Trying fallback multi-threshold approach...")
        
        # Convert to grayscale
        gray = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2GRAY)
        
        # Test multiple binary thresholds
        thresholds = [100, 128, 150]
        fallback_results = []
        
        for threshold in thresholds:
            # Apply binary threshold
            _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
            
            # Scale up by factor of 3
            scaled = cv2.resize(binary, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

            # Convert back to PIL Image
            fallback_image = Image.fromarray(scaled)
            
            # Save for debugging
            #fallback_image.save(f"ocr_screenshot_{timestamp}_fallback_thresh_{threshold}.png")
            
            # Extract text
            fallback_result = ocr_analyzer.extract_text_with_confidence(fallback_image)
            fallback_result['threshold'] = threshold
            fallback_result['preprocessing'] = 'fallback'
            fallback_results.append(fallback_result)
            
            print(f"   📊 Fallback threshold {threshold}: {fallback_result['character_count']} characters, {fallback_result['confidence']:.1f}% confidence")
        
        # Choose best result
        all_results = [ocr_result] + fallback_results
        best_result = max(all_results, key=lambda x: x['character_count'] if x['character_count'] > 0 else -1)
        
        print(f"🏆 Best result: {best_result['preprocessing']} preprocessing with {best_result['character_count']} characters")
        
        # if best_result['text']:
        #     print("🔄 Auto-correcting extracted text...")
        #     corrected_text = autocorrect_text(best_result['text'])
        #     best_result['text'] = clean_text(corrected_text)
        #     best_result['corrected'] = True
        
        # Print detailed OCR analysis
        ocr_analyzer.print_ocr_analysis(best_result)
        
        # Print the entire extracted text
        print(f"\n📄 COMPLETE EXTRACTED TEXT:")
        print("="*60)
        print(best_result['text'])
        print("="*60)
        
        return best_result
        
    except Exception as e:
        print(f"❌ Error in enhanced OCR extraction: {e}")
        session_manager.log_action("OCR_ERROR", f"Enhanced OCR extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return {'text': '', 'confidence': 0, 'processing_time': 0, 'word_count': 0, 'character_count': 0, 'error': str(e)}

def fill_empty_textarea_and_submit(driver, extracted_text):
    """
    Fill empty textarea with extracted text and submit
    """
    global session_manager
    
    try:
        print("✏️ Filling empty textarea with extracted text...")
        
        # Click on textarea to focus
        textarea = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[3]/textarea"))
        )
        textarea.click()
        time.sleep(1)
        
        # Clear any existing text and paste extracted text
        textarea.clear()
        textarea.send_keys(extracted_text)
        print(f"✅ Successfully filled textarea with {len(extracted_text)} characters")
        
        # Save the text
        save_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[5]/div[2]/button[1]"))
        )
        driver.execute_script("arguments[0].click();", save_button)
        time.sleep(2)
        print("✅ Text saved successfully")
        
        # Submit the extracted text
        submit_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[5]/div[2]/button[4]"))
        )
        driver.execute_script("arguments[0].click();", submit_button)
        time.sleep(3)
        print("✅ Text submitted successfully")
        
        # Go to next page
        next_page_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
        )
        driver.execute_script("arguments[0].click();", next_page_link)
        time.sleep(2)
        print("✅ Successfully moved to next page")
        
        session_manager.log_action("FILLED_EMPTY", f"Filled empty textarea with {len(extracted_text)} characters and submitted")
        return True
        
    except Exception as e:
        print(f"❌ Error filling textarea and submitting: {e}")
        session_manager.log_action("FILL_ERROR", f"Failed to fill textarea: {str(e)}")
        return False


def disapprove_transcription(driver):
    """
    Disapprove transcription and navigate to another project
    """
    global session_manager
    
    try:
        print("❌ Disapproving transcription - navigating to another project...")
        
        # First try to navigate directly to the URL
        try:
            print("🔄 Attempting to navigate to next reviewable asset URL...")
            driver.get("https://crowd.loc.gov/next-reviewable-asset/")
            time.sleep(2)
            print("✅ Navigated to next reviewable asset successfully!")
            session_manager.log_action("DISAPPROVED", "Moved to another project via URL due to low accuracy")
        except Exception as url_error:
            print(f"❌ Failed to navigate via URL: {url_error}")
            
            # Fallback: Click the link to go to another project using XPath
            try:
                print("🔄 Falling back to XPath navigation...")
                another_project_link = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[1]/div[1]/a[2]/span[1]"))
                )
                driver.execute_script("arguments[0].click();", another_project_link)
                time.sleep(2)
                print("✅ Navigated to another project successfully via XPath!")
                session_manager.log_action("DISAPPROVED", "Moved to another project via XPath due to low accuracy")
            except Exception as xpath_error:
                print(f"❌ Failed to navigate via XPath: {xpath_error}")
                session_manager.log_action("ERROR", f"Both URL and XPath navigation failed: URL={str(url_error)}, XPath={str(xpath_error)}")
            
    except Exception as e:
        print(f"❌ Error disapproving transcription: {e}")
        session_manager.log_action("ERROR", f"Disapprove failed: {str(e)}")


def auto_review_general(driver, initial_navigation=True, initial_url=None):
    """
    Modified auto-review function with empty textarea check
    """
    global window_manager, ocr_analyzer, session_manager

    if not window_manager:
        window_manager = WindowManager(driver)
    
    try:
        print("\n" + "="*60)
        print("🚀 STARTING GENERAL AUTO-REVIEW PROCESS")
        print("="*60)
        
        session_manager.log_action("START_REVIEW", "Beginning auto-review process")
        
        # Navigation logic (existing code)
        if initial_navigation and initial_url:
            print("🔄 Navigating to initial reviewable asset...")
            if not window_manager.safe_navigate(initial_url):
                print("❌ Failed to navigate to initial reviewable asset")
                session_manager.increment_error()
                return
            time.sleep(3)
        else:
            print("🔄 Continuing from current page...")
            time.sleep(2)
        
        # Click on the review link (existing code)
        print("🔍 Looking for review link...")
        review_link = None
        
        review_xpaths = [
            "//ul/li[2]/a",
            "//li[2]/a",
            "//a[contains(@href, 'review')]",
            "//a[contains(text(), 'Review')]",
            "//a[contains(text(), 'review')]"
        ]
        
        for xpath in review_xpaths:
            try:
                print(f"🔍 Trying XPath: {xpath}")
                review_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                print(f"✅ Found review link with XPath: {xpath}")
                break
            except:
                continue
        
        if not review_link:
            print("❌ Could not find review link. Manual navigation needed...")
            print("Please manually click on the review/transcription link")
            print("Then press Enter to continue with the automation")
            input("Press Enter after you've navigated to the review page...")
        else:
            driver.execute_script("arguments[0].click();", review_link)
            time.sleep(3)
        
        # **NEW: Check if textarea is empty before proceeding**
        if check_and_skip_empty_textarea(driver):
            print("✅ Skipped empty textarea - moving to next document")
            session_manager.increment_processed()
            return  # Exit early, don't do OCR processing
        
        # Continue with existing OCR processing only if textarea has content
        current_review_url = driver.current_url
        session_manager.log_action("REVIEW_PAGE", f"Navigated to: {current_review_url}")
        
        # Extract OCR text using simplified method
        ocr_result = extract_ocr_text_simplified()
        
        # Get the transcribed text from the form
        print("📝 Getting transcribed text...")
        transcribed_text = get_transcribed_text(driver)
        
        # Compare and decide action (existing logic)
        if transcribed_text and ocr_result and ocr_result['text']:
            similarity = calculate_similarity_improved(transcribed_text, ocr_result['text'])
            
            print(f"\n📊 COMPARISON RESULTS:")
            print(f"📝 Transcribed text length: {len(transcribed_text)} characters")
            print(f"📝 OCR text length: {len(ocr_result['text'])} characters")
            print(f"🎯 Text similarity: {similarity:.2%}")
            print(f"⭐ OCR confidence: {ocr_result['confidence']:.1f}%")
            
            session_manager.log_action("COMPARISON", f"Similarity: {similarity:.2%}, OCR Confidence: {ocr_result['confidence']:.1f}%")
            
            # Decision logic
            if (similarity > 0.3 and ocr_result['confidence'] > 30) or (len(transcribed_text) < 30):
                print("✅ High threshold met - approving transcription...")
                session_manager.log_detailed_comparison(
                    transcribed_text=transcribed_text,
                    ocr_text=ocr_result['text'],
                    similarity=similarity,
                    confidence=ocr_result['confidence'],
                    action_taken="TEXT_APPROVED"
                )
                approve_transcription(driver)
                session_manager.increment_approved()
            elif (similarity > 0.05 and ocr_result['confidence'] > 20) or (len(transcribed_text) < 30):
                print("⚠️ Low threshold - still approving...")
                session_manager.log_detailed_comparison(
                    transcribed_text=transcribed_text,
                    ocr_text=ocr_result['text'],
                    similarity=similarity,
                    confidence=ocr_result['confidence'],
                    action_taken="TEXT_APPROVED"
                )
                approve_transcription(driver)
                session_manager.increment_approved()
            else:
                print("❌ Extremely low similarity - disapproving transcription...")
                session_manager.log_detailed_comparison(
                    transcribed_text=transcribed_text,
                    ocr_text=ocr_result['text'],
                    similarity=similarity,
                    confidence=ocr_result['confidence'],
                    action_taken="TEXT_REJECTED"
                )
                disapprove_transcription(driver)
                session_manager.increment_rejected()
        else:
            print("❌ Could not extract or compare text - going back to review list...")
            disapprove_transcription(driver)
            session_manager.increment_error()
            
        session_manager.increment_processed()
        print("✅ Review process completed for this document!")
        
    except Exception as e:
        print(f"❌ Error in auto-review process: {e}")
        session_manager.log_action("ERROR", f"Auto-review failed: {str(e)}")
        session_manager.increment_error()
        import traceback
        traceback.print_exc()
        
        # Try to recover
        if window_manager:
            window_manager.recover_from_window_error()

def autocorrect_text(text):
    """
    Auto-correct text using TextBlob for improved accuracy
    """
    try:
        print("🔄 Auto-correcting extracted text...")
        
        # Use TextBlob for basic spelling correction
        blob = TextBlob(text)
        corrected = blob.correct()
        
        correction_ratio = len(str(corrected)) / len(text) if text else 0
        print(f"📝 Correction ratio: {correction_ratio:.2f}")
        
        return str(corrected)
        
    except Exception as e:
        print(f"❌ Error in autocorrect: {e}")
        return text

def get_transcribed_text(driver):
    """
    Get the transcribed text from the review form with fallback methods
    """
    try:
        print("📝 Getting transcribed text from form...")
        
        # Try multiple XPath options for the textarea
        textarea_xpaths = [
            "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[3]/textarea",
            "//textarea",
            "//form//textarea",
            "//textarea[@name='text']",
            "//textarea[contains(@class, 'transcription')]"
        ]
        
        textarea = None
        for xpath in textarea_xpaths:
            try:
                print(f"🔍 Trying textarea XPath: {xpath}")
                textarea = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                print(f"✅ Found textarea with XPath: {xpath}")
                break
            except:
                continue
        
        if not textarea:
            print("❌ Could not find textarea. Checking page structure...")
            textareas = driver.find_elements(By.TAG_NAME, "textarea")
            print(f"📝 Found {len(textareas)} textareas on page")
            if textareas:
                textarea = textareas[0]  # Use first textarea found
                print("✅ Using first textarea found")
            else:
                print("❌ No textareas found on page")
                return None
        
        text = textarea.get_attribute("value")
        cleaned_text = clean_text(text)
        
        print(f"📝 Transcribed text length: {len(cleaned_text)} characters")
        if cleaned_text:
            preview = cleaned_text[:100] + "..." if len(cleaned_text) > 100 else cleaned_text
            print(f"📄 Preview: {preview}")
        
        return cleaned_text
        
    except Exception as e:
        print(f"❌ Error getting transcribed text: {e}")
        return None

def clean_text(text):
    """
    Clean and normalize text for comparison
    """
    if not text:
        return ""
    
    # Remove extra whitespace, normalize case
    text = re.sub(r'\s+', ' ', text.strip())
    text = text.lower()
    
    # Remove common OCR artifacts and special characters
    text = re.sub(r'[^\w\s\.,;:!?-]', '', text)
    
    return text

def calculate_similarity_improved(text1, text2):
    """
    Calculate similarity between two texts with improved algorithm and detailed metrics
    """
    if not text1 or not text2:
        return 0.0
    
    # Split into words for better comparison
    words1 = set(text1.split())
    words2 = set(text2.split())
    
    # Calculate word-based similarity
    common_words = words1.intersection(words2)
    total_words = words1.union(words2)
    
    if not total_words:
        return 0.0
    
    word_similarity = len(common_words) / len(total_words)
    
    # Also use sequence-based similarity
    sequence_similarity = difflib.SequenceMatcher(None, text1, text2).ratio()
    
    # Calculate character-level similarity
    char_similarity = difflib.SequenceMatcher(None, text1, text2).ratio()
    
    # Combine similarities (weighted average)
    final_similarity = (word_similarity * 0.8) + (sequence_similarity * 0.1) + (char_similarity * 0.1)
    
    # Print detailed similarity metrics
    print(f"\n📊 SIMILARITY ANALYSIS:")
    print(f"📝 Word-based similarity: {word_similarity:.2%}")
    print(f"📝 Sequence similarity: {sequence_similarity:.2%}")
    print(f"📝 Character similarity: {char_similarity:.2%}")
    print(f"📝 Final weighted similarity: {final_similarity:.2%}")
    print(f"📝 Common words: {len(common_words)}/{len(total_words)}")
    
    return final_similarity

def approve_transcription(driver):
    """
    Approve the transcription if similarity is good with fallback methods
    """
    global session_manager
    
    try:
        print("✅ Approving transcription...")
        
        # Try multiple XPath options for the approve button
        approve_xpaths = [
            "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[5]/button[2]",
            "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[5]/div[2]/button[4]",
            "//button[contains(text(), 'Accept')]",
            "//button[contains(text(), 'accept')]",
            "//button[@type='submit']",
            "//form//button[1]",
            "//input[@type='submit']"
        ]

        approve_button = None
        for xpath in approve_xpaths:
            try:
                print(f"🔍 Trying approve XPath: {xpath}")
                approve_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                print(f"✅ Found approve button with XPath: {xpath}")
                break
            except:
                continue
        
        if not approve_button:
            print("❌ Could not find approve button. Looking for all buttons...")
            buttons = driver.find_elements(By.TAG_NAME, "button")
            print(f"🔘 Found {len(buttons)} buttons on page")
            
            # Try to find button by text content
            for button in buttons:
                try:
                    text = button.text.lower()
                    if 'approve' in text or 'submit' in text:
                        approve_button = button
                        print(f"✅ Found approve button by text: '{button.text}'")
                        break
                except:
                    continue
            
            if not approve_button and buttons:
                approve_button = buttons[0]  # Use first button as fallback
                print("⚠️ Using first button as fallback")
        
        if approve_button:
            # JavaScript click to bypass intercepted click issues
            try:
                driver.execute_script("arguments[0].click();", approve_button)
                time.sleep(4)
                print("✅ Transcription approved successfully!")
                session_manager.log_action("APPROVED", "Transcription approved")
                
                # Click the next required element after approval
                try:
                    time.sleep(3)
                    print("🔍 Looking for next element to click...")
                    next_element = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[1]/div[1]/a[2]/span[1]"))
                    )
                    driver.execute_script("arguments[0].click();", next_element)
                    time.sleep(2)
                    print("✅ Next element clicked successfully!")
                    session_manager.log_action("CLICKED", "Next element clicked after approval")
                except Exception as e:
                    print(f"❌ Failed to click next element: {e}")
                    session_manager.log_action("ERROR", f"Next element click failed: {str(e)}")
                    try:
                        next_element = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[5]/div[2]/button[4]"))
                        )
                        next_element.click()
                    except Exception as e:
                        driver.refresh()
                        next_element = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
                        )
                        next_element.click()
                
            except Exception as e:
                print(f"❌ JavaScript click failed: {e}")
                session_manager.log_action("ERROR", f"JavaScript click failed: {str(e)}")
                driver.refresh()
                next_element = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
                )
                next_element.click()
        else:
            print("❌ Could not find approve button")
            session_manager.log_action("ERROR", "Could not find approve button")
            driver.refresh()
            next_element = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
            )
            next_element.click()

    except Exception as e:
        print(f"❌ Error approving transcription: {e}")
        session_manager.log_action("ERROR", f"Approve failed: {str(e)}")

def go_back_to_review_list(driver):
    """
    Go back to the review list with fallback methods
    """
    global window_manager, session_manager
    
    try:
        print("🔄 Going back to review list...")
        
        # Try multiple methods to go back
        # Method 1: Look for back button
        back_xpaths = [
            "//button[contains(text(), 'Back')]",
            "//a[contains(text(), 'Back')]",
            "//button[contains(text(), 'back')]",
            "//a[contains(text(), 'back')]",
            "//a[contains(text(), 'Review')]",
            "//a[contains(@href, 'review')]"
        ]
        
        back_button = None
        for xpath in back_xpaths:
            try:
                print(f"🔍 Trying back XPath: {xpath}")
                back_button = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                print(f"✅ Found back button with XPath: {xpath}")
                break
            except:
                continue
        
        if back_button:
            back_button.click()
            time.sleep(2)
            print("✅ Successfully went back to review list")
            session_manager.log_action("BACK", "Returned to review list")
        else:
            # Method 2: Navigate directly to review list
            print("🔄 Direct navigation to review list...")
            if window_manager.safe_navigate("https://crowd.loc.gov/campaigns/walt-whitman/addenda/mss1863002457/mss1863002457-51/"):
                print("✅ Successfully navigated to review list")
                session_manager.log_action("BACK", "Direct navigation to review list")
            else:
                print("❌ Failed to navigate back to review list")
                session_manager.log_action("ERROR", "Failed to navigate back")
                
    except Exception as e:
        print(f"❌ Error going back to review list: {e}")
        session_manager.log_action("ERROR", f"Go back failed: {str(e)}")

def check_and_skip_empty_textarea(driver):
    """
    Check if textarea is empty and handle accordingly
    Returns True if textarea was empty (and handled), False if has content
    """
    global session_manager
    
    try:
        
        # Wait for textarea to be present
        textarea = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "/html/body/main/div[2]/div[2]/div[3]/div[1]/form/div[3]/textarea"))
        )
        
        # Get textarea value
        textarea_value = textarea.get_attribute("value")
        
        # Check if empty or just whitespace
        if not textarea_value or not textarea_value.strip():
            print("📝 Textarea is empty - extracting OCR text to fill it...")
            session_manager.log_action("EMPTY_TEXTAREA", "Textarea is empty, extracting OCR text")
            
            # Extract OCR text
            ocr_result = extract_ocr_text_simplified()
            
            if ocr_result and ocr_result['text'] and ocr_result['text'].strip():
                print(f"📝 OCR extracted {len(ocr_result['text'])} characters with {ocr_result['confidence']:.1f}% confidence")
                
                # Check if confidence is at least 40%
                if ocr_result['confidence'] >= 60:
                    print("✅ OCR confidence is sufficient (≥60%) - filling textarea...")
                    # Fill textarea and submit
                    if fill_empty_textarea_and_submit(driver, ocr_result['text']):
                        session_manager.increment_processed()
                        return True
                    else:
                        return False
                else:
                    print(f"❌ OCR confidence too low ({ocr_result['confidence']:.1f}%) - skipping to next document...")
                    session_manager.log_action("LOW_CONFIDENCE", f"OCR confidence {ocr_result['confidence']:.1f}% below 60% threshold")
                    
                    # Navigate to next document due to low confidence
                    try:
                        next_link = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
                        )
                        driver.execute_script("arguments[0].click();", next_link)
                        time.sleep(2)
                        print("✅ Successfully moved to next document due to low confidence")
                        session_manager.increment_processed()
                        return True
                    except Exception as e:
                        print(f"❌ Failed to move to next document: {e}")
                        return False
            else:
                print("❌ No text extracted from OCR - skipping to next document...")
                # Click next link to skip
                try:
                    next_link = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
                    )
                    driver.execute_script("arguments[0].click();", next_link)
                    time.sleep(2)
                    print("✅ Successfully moved to next document")
                    session_manager.increment_processed()
                    return True
                except Exception as e:
                    print(f"❌ Failed to move to next document: {e}")
                    return False
        else:
            print(f"📝 Textarea has content ({len(textarea_value.strip())} characters) - proceeding with review...")
            return False
            
    except Exception as e:
        print(f"❌ Error checking textarea: {e}")
        session_manager.log_action("CHECK_ERROR", f"Error checking textarea: {str(e)}")
        return False

def continuous_review_loop(driver, max_reviews=3000):
    """Updated continuous review loop with rate limiting"""
    global session_manager, ocr_analyzer, rate_limiter
    
    # Initialize rate limiter if not already done
    if rate_limiter is None:
        rate_limiter = RateLimiter(max_reviews=4, time_window=60)
    
    print("\n" + "="*60)
    print("🔄 STARTING CONTINUOUS REVIEW LOOP WITH RATE LIMITING")
    print("="*60)
    print(f"📊 Max reviews: {max_reviews}")
    print(f"🚦 Rate limit: 4 reviews per minute")
    print("Press Ctrl+C to stop at any time")
    print("="*60)
    
    reviews_completed = 0
    
    try:
        initial_url = "https://crowd.loc.gov/campaigns/walt-whitman/addenda/mss1863002457/mss1863002457-51/"
        
        while reviews_completed < max_reviews:
            # Apply rate limiting
            rate_limiter.wait_if_needed()
            
            print(f"\n🔄 Review #{reviews_completed + 1}/{max_reviews}")
            print(f"🚦 Reviews in last minute: {rate_limiter.get_reviews_in_window()}/4")
            print("-" * 40)
            
            # Only navigate to initial URL on first review
            if reviews_completed == 0:
                auto_review_general(driver, initial_navigation=True, initial_url=initial_url)
            else:
                auto_review_general(driver, initial_navigation=False)
            
            reviews_completed += 1
                
        print("\n✅ Continuous review loop completed!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Review loop stopped by user")
        session_manager.log_action("STOPPED", f"User stopped after {reviews_completed} reviews")
        
    except Exception as e:
        print(f"\n❌ Error in continuous review loop: {e}")
        session_manager.log_action("ERROR", f"Loop failed: {str(e)}")
        
    finally:
        # Print final statistics
        print("\n" + "="*60)
        print("📊 FINAL STATISTICS")
        print("="*60)
        print(f"📝 Reviews completed: {reviews_completed}")
        session_manager.print_session_summary()
        ocr_analyzer.print_session_stats()

def main():
    """
    Main function to run the LOC review automation
    """
    global window_manager, session_manager, ocr_analyzer
    
    print("🚀 LOC Review Automation Started!")
    print("="*60)
    
    # Setup Chrome driver
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    driver = uc.Chrome(options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    try:
        # Initialize window manager
        window_manager = WindowManager(driver)
        
        # Navigate to LOC crowd page
        print("🌐 Navigating to LOC Crowd...")
        driver.get("https://crowd.loc.gov")
        
        # Wait for user to login
        print("\n" + "="*60)
        print("🔐 PLEASE LOG IN")
        print("="*60)
        print("Please log in to your LOC account manually")
        print("Then press Enter to continue with automation")
        print("="*60)
        input("Press Enter after logging in...")
        
        # Ask user for review mode
        print("\n" + "="*60)
        print("🎯 REVIEW MODE SELECTION")
        print("="*60)
        print("1. Single Review - Review one document")
        print("2. Continuous Review - Review multiple documents")
        print("="*60)
        
        mode = input("Enter your choice (1 or 2): ").strip()
        
        if mode == "1":
            print("🔍 Starting single review...")
            auto_review_general(driver, True, "https://crowd.loc.gov/campaigns/walt-whitman/addenda/mss1863002457/mss1863002457-51/")
        elif mode == "2":
            max_reviews = input("Enter max number of reviews (default 10): ").strip()
            try:
                max_reviews = int(max_reviews) if max_reviews else 10
            except ValueError:
                max_reviews = 10
            
            print(f"🔄 Starting continuous review (max {max_reviews})...")
            continuous_review_loop(driver, max_reviews)
        else:
            print("❌ Invalid choice. Starting single review...")
            auto_review_general(driver)
            
    except Exception as e:
        print(f"❌ Error in main function: {e}")
        session_manager.log_action("MAIN_ERROR", f"Main function failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        try:
            print("\n🔄 Cleaning up...")
            session_manager.print_session_summary()
            #ocr_analyzer.print_session_stats()
            
            print("Press Enter to close the browser...")
            input()
            driver.quit()
            
        except Exception as e:
            print(f"❌ Error during cleanup: {e}")

if __name__ == "__main__":
    main()
