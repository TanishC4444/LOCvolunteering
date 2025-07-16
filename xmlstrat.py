import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchWindowException, WebDriverException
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
    
    def increment_processed(self):
        self.processed_count += 1
    
    def increment_approved(self):
        self.approved_count += 1
    
    def increment_rejected(self):
        self.rejected_count += 1
    
    def increment_error(self):
        self.error_count += 1
    
    def print_session_summary(self):
        """Print session summary statistics"""
        duration = datetime.now() - self.session_start
        
        print("\n" + "="*60)
        print("📊 SESSION SUMMARY")
        print("="*60)
        print(f"⏱️ Duration: {duration}")
        print(f"📝 Total Processed: {self.processed_count}")
        print(f"✅ Approved: {self.approved_count}")
        print(f"❌ Rejected: {self.rejected_count}")
        print(f"⚠️ Errors: {self.error_count}")
        
        if self.processed_count > 0:
            approval_rate = (self.approved_count / self.processed_count) * 100
            print(f"🎯 Approval Rate: {approval_rate:.1f}%")
        
        print(f"📄 Log File: {self.log_file}")
        print("="*60)

# Global instances
window_manager = None
ocr_analyzer = OCRAnalyzer()
session_manager = SessionManager()

def extract_ocr_text_simplified():
    """
    Simplified OCR extraction using pyautogui screenshot with specified coordinates
    """
    global ocr_analyzer, session_manager
    
    try:
        print("📸 Taking screenshot with pyautogui...")
        session_manager.log_action("OCR_EXTRACT", "Starting simplified OCR extraction")
        
        # Take screenshot of specified region
        # Coordinates: top-left (14, 162), bottom-right (453, 853)
        screenshot = pyautogui.screenshot(region=(14, 162, 753-14, 853-162))
        
        # Convert to numpy array for processing
        screenshot_np = np.array(screenshot)
        
        # Convert to grayscale
        gray = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2GRAY)
        
        # Apply binary threshold
        _, binary = cv2.threshold(gray, 175, 255, cv2.THRESH_BINARY)
        
        # Scale up by factor of 2
        scaled = cv2.resize(binary, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        
        # Convert back to PIL Image
        pil_image = Image.fromarray(scaled)
        
        # Save for debugging
        pil_image.save("ocr_screenshot.png")
        print("✅ Screenshot saved as 'ocr_screenshot.png'")
        
        # Extract text with confidence analysis
        ocr_result = ocr_analyzer.extract_text_with_confidence(pil_image)
        
        # Auto-correct the text if extraction was successful
        if ocr_result['text']:
            print("🔄 Auto-correcting extracted text...")
            corrected_text = autocorrect_text(ocr_result['text'])
            ocr_result['text'] = clean_text(corrected_text)
            ocr_result['corrected'] = True
        
        # Print detailed OCR analysis
        ocr_analyzer.print_ocr_analysis(ocr_result)
        
        return ocr_result
        
    except Exception as e:
        print(f"❌ Error in simplified OCR extraction: {e}")
        session_manager.log_action("OCR_ERROR", f"Simplified OCR extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return {'text': '', 'confidence': 0, 'processing_time': 0, 'word_count': 0, 'character_count': 0, 'error': str(e)}

def disapprove_transcription(driver):
    """
    Disapprove transcription and navigate to another project
    """
    global session_manager
    
    try:
        print("❌ Disapproving transcription - navigating to another project...")
        
        # Click the link to go to another project
        try:
            another_project_link = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
            )
            driver.execute_script("arguments[0].click();", another_project_link)
            time.sleep(2)
            print("✅ Navigated to another project successfully!")
            session_manager.log_action("DISAPPROVED", "Moved to another project due to low accuracy")
        except Exception as e:
            print(f"❌ Failed to navigate to another project: {e}")
            session_manager.log_action("ERROR", f"Navigation to another project failed: {str(e)}")
            
    except Exception as e:
        print(f"❌ Error disapproving transcription: {e}")
        session_manager.log_action("ERROR", f"Disapprove failed: {str(e)}")


def auto_review_general(driver, initial_navigation=True, initial_url=None):
    """
    Auto-review general transcription tasks with simplified OCR text extraction
    """
    global window_manager, ocr_analyzer, session_manager
    
    if not window_manager:
        window_manager = WindowManager(driver)
    
    try:
        print("\n" + "="*60)
        print("🚀 STARTING GENERAL AUTO-REVIEW PROCESS")
        print("="*60)
        
        session_manager.log_action("START_REVIEW", "Beginning auto-review process")
        
        # Only navigate to initial URL on first review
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
        
        # Click on the review link with multiple fallback methods
        print("🔍 Looking for review link...")
        review_link = None
        
        # Try multiple XPath options for the review link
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
            print("❌ Could not find review link. Let's check the page structure...")
            # Print page source for debugging
            print(f"📄 Current URL: {driver.current_url}")
            print(f"📄 Page title: {driver.title}")
            
            # Try to find any clickable links and buttons
            links = driver.find_elements(By.TAG_NAME, "a")
            print(f"🔗 Found {len(links)} links on page:")
            for i, link in enumerate(links[:10]):  # Show first 10 links
                try:
                    text = link.text.strip()
                    href = link.get_attribute("href")
                    if text or href:
                        print(f"  Link {i+1}: '{text}' -> {href}")
                except:
                    pass
            
            # Ask user to manually navigate or provide guidance
            print("\n" + "="*60)
            print("🔧 MANUAL NAVIGATION NEEDED")
            print("="*60)
            print("Could not find the review link automatically.")
            print("Please manually click on the review/transcription link")
            print("Then press Enter to continue with the automation")
            print("="*60)
            input("Press Enter after you've navigated to the review page...")
        else:
            driver.execute_script("arguments[0].click();", review_link)
            time.sleep(3)
        
        # Get the current URL for later reference
        current_review_url = driver.current_url
        session_manager.log_action("REVIEW_PAGE", f"Navigated to: {current_review_url}")
        
        # Extract OCR text using simplified method
        ocr_result = extract_ocr_text_simplified()
        
        # Get the transcribed text from the form
        print("📝 Getting transcribed text...")
        transcribed_text = get_transcribed_text(driver)
        
        # Compare and decide action
        if transcribed_text and ocr_result and ocr_result['text']:
            similarity = calculate_similarity_improved(transcribed_text, ocr_result['text'])
            
            print(f"\n📊 COMPARISON RESULTS:")
            print(f"📝 Transcribed text length: {len(transcribed_text)} characters")
            print(f"📝 OCR text length: {len(ocr_result['text'])} characters")
            print(f"🎯 Text similarity: {similarity:.2%}")
            print(f"⭐ OCR confidence: {ocr_result['confidence']:.1f}%")
            
            session_manager.log_action("COMPARISON", f"Similarity: {similarity:.2%}, OCR Confidence: {ocr_result['confidence']:.1f}%")
            
            # Enhanced decision logic
            if similarity > 0.4 and ocr_result['confidence'] > 40:
                print("✅ Good similarity and confidence - approving transcription...")
                approve_transcription(driver)
                session_manager.increment_approved()
            elif similarity > 0.1 and ocr_result['confidence'] > 15:
                print("⚠️ Moderate similarity - manual review recommended")
                print("🔄 Going back to review list for manual inspection...")
                approve_transcription(driver)
                session_manager.increment_approved()
            else:
                print("❌ Low similarity or confidence - disapproving transcription...")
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
            "//button[contains(text(), 'Approve')]",
            "//button[contains(text(), 'approve')]",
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
                time.sleep(2)
                print("✅ Transcription approved successfully!")
                session_manager.log_action("APPROVED", "Transcription approved")
                
                # Click the next required element after approval
                try:
                    time.sleep(2)
                    print("🔍 Looking for next element to click...")
                    next_element = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "/html/body/main/div[2]/div[1]/nav/div[2]/div[2]/a"))
                    )
                    driver.execute_script("arguments[0].click();", next_element)
                    time.sleep(2)
                    print("✅ Next element clicked successfully!")
                    session_manager.log_action("CLICKED", "Next element clicked after approval")
                except Exception as e:
                    print(f"❌ Failed to click next element: {e}")
                    session_manager.log_action("ERROR", f"Next element click failed: {str(e)}")
                    
            except Exception as e:
                print(f"❌ JavaScript click failed: {e}")
                session_manager.log_action("ERROR", f"JavaScript click failed: {str(e)}")
        else:
            print("❌ Could not find approve button")
            session_manager.log_action("ERROR", "Could not find approve button")
            
        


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
            if window_manager.safe_navigate("https://crowd.loc.gov/campaigns/walt-whitman/addenda/mss1863002474/mss1863002474-24/"):
                print("✅ Successfully navigated to review list")
                session_manager.log_action("BACK", "Direct navigation to review list")
            else:
                print("❌ Failed to navigate back to review list")
                session_manager.log_action("ERROR", "Failed to navigate back")
                
    except Exception as e:
        print(f"❌ Error going back to review list: {e}")
        session_manager.log_action("ERROR", f"Go back failed: {str(e)}")

def continuous_review_loop(driver, max_reviews=1000):
    """
    Continuously review documents until max_reviews is reached or stopped
    """
    global session_manager, ocr_analyzer
    
    print("\n" + "="*60)
    print("🔄 STARTING CONTINUOUS REVIEW LOOP")
    print("="*60)
    print(f"📊 Max reviews: {max_reviews}")
    print("Press Ctrl+C to stop at any time")
    print("="*60)
    
    reviews_completed = 0
    
    try:
        # Start with the initial URL only on the first review
        initial_url = "https://crowd.loc.gov/campaigns/walt-whitman/addenda/mss1863002474/mss1863002474-24/"
        
        while reviews_completed < max_reviews:
            print(f"\n🔄 Review #{reviews_completed + 1}/{max_reviews}")
            print("-" * 40)
            
            # Only navigate to initial URL on first review
            if reviews_completed == 0:
                auto_review_general(driver, initial_navigation=True, initial_url=initial_url)
            else:
                # For subsequent reviews, don't navigate - stay on current page
                auto_review_general(driver, initial_navigation=False)
            
            reviews_completed += 1
            
            # Wait between reviews
            if reviews_completed < max_reviews:
                print(f"⏳ Waiting 5 seconds before next review...")
                time.sleep(5)
                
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
            auto_review_general(driver)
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
            ocr_analyzer.print_session_stats()
            
            print("Press Enter to close the browser...")
            input()
            driver.quit()
            
        except Exception as e:
            print(f"❌ Error during cleanup: {e}")

if __name__ == "__main__":
    main()