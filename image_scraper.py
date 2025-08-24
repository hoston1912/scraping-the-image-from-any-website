#!/usr/bin/env python3
"""
Image Scraper for Infinite Scrolling Websites
This script scrapes all images from a website, handling infinite scrolling and dynamic content loading.
"""

import os
import time
import requests
import zipfile
from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import re

class ImageScraper:
    def __init__(self, url, output_dir="scraped_images"):
        self.url = url
        self.output_dir = output_dir
        self.driver = None
        self.scraped_images = set()
        self.image_urls = []
        
        # Create output directory
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def setup_driver(self):
        """Setup Chrome driver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")
        chrome_options.add_argument("--disable-features=VizDisplayCompositor")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.set_page_load_timeout(60)
            return True
        except Exception as e:
            print(f"Failed to setup Chrome driver: {str(e)}")
            return False
    
    def scroll_to_bottom(self, max_scrolls=50):
        """Scroll to bottom to trigger infinite loading"""
        print("Scrolling to load all content...")
        
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            try:
                # Scroll down
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                
                # Wait for new content to load
                time.sleep(2)
                
                # Calculate new scroll height
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                
                if new_height == last_height:
                    # Try scrolling a bit more to ensure we're at the bottom
                    self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(3)
                    new_height = self.driver.execute_script("return document.body.scrollHeight")
                    
                    if new_height == last_height:
                        print("Reached bottom of page")
                        break
                
                last_height = new_height
                scroll_count += 1
                print(f"Scroll {scroll_count}/{max_scrolls} - Page height: {new_height}")
                
            except Exception as e:
                print(f"Error during scrolling: {str(e)}")
                break
        
        print(f"Completed scrolling after {scroll_count} attempts")
    
    def extract_image_urls(self):
        """Extract all image URLs from the page"""
        print("Extracting image URLs...")
        
        try:
            # Get page source after scrolling
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Find all img tags
            img_tags = soup.find_all('img')
            
            for img in img_tags:
                src = img.get('src')
                if src:
                    # Convert relative URLs to absolute URLs
                    absolute_url = urljoin(self.url, src)
                    if absolute_url not in self.scraped_images:
                        self.scraped_images.add(absolute_url)
                        self.image_urls.append(absolute_url)
            
            # Also look for background images in CSS
            style_tags = soup.find_all('style')
            for style in style_tags:
                if style.string:
                    # Find background-image URLs
                    bg_images = re.findall(r'background-image:\s*url\(["\']?([^"\')\s]+)["\']?\)', style.string)
                    for bg_img in bg_images:
                        absolute_url = urljoin(self.url, bg_img)
                        if absolute_url not in self.scraped_images:
                            self.scraped_images.add(absolute_url)
                            self.image_urls.append(absolute_url)
            
            # Also check for data-src and other lazy loading attributes
            for img in img_tags:
                for attr in ['data-src', 'data-lazy', 'data-original']:
                    src = img.get(attr)
                    if src:
                        absolute_url = urljoin(self.url, src)
                        if absolute_url not in self.scraped_images:
                            self.scraped_images.add(absolute_url)
                            self.image_urls.append(absolute_url)
            
            print(f"Found {len(self.image_urls)} unique images")
            
        except Exception as e:
            print(f"Error extracting image URLs: {str(e)}")
    
    def download_images(self):
        """Download all images"""
        print("Downloading images...")
        
        downloaded_count = 0
        failed_count = 0
        
        for i, image_url in enumerate(self.image_urls):
            try:
                # Generate filename from URL
                parsed_url = urlparse(image_url)
                filename = os.path.basename(parsed_url.path)
                
                # If no extension or invalid filename, create one
                if not filename or '.' not in filename:
                    filename = f"image_{i}.jpg"
                elif filename.startswith('.'):
                    filename = f"image_{i}{filename}"
                
                # Ensure filename is valid
                filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
                
                filepath = os.path.join(self.output_dir, filename)
                
                # Download image
                response = requests.get(image_url, timeout=30, stream=True)
                response.raise_for_status()
                
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                downloaded_count += 1
                print(f"Downloaded: {filename}")
                
            except Exception as e:
                failed_count += 1
                print(f"Failed to download {image_url}: {str(e)}")
        
        print(f"Download completed: {downloaded_count} successful, {failed_count} failed")
        return downloaded_count
    
    def create_zip(self):
        """Create a zip file containing all downloaded images"""
        zip_filename = f"scraped_images_{int(time.time())}.zip"
        
        with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(self.output_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, self.output_dir)
                    zipf.write(file_path, arcname)
        
        print(f"Created zip file: {zip_filename}")
        return zip_filename
    
    def scrape(self):
        """Main scraping method"""
        try:
            print(f"Starting to scrape images from: {self.url}")
            
            # Setup driver
            if not self.setup_driver():
                return None
            
            # Navigate to URL
            print("Loading page...")
            self.driver.get(self.url)
            print("Page loaded, waiting for content...")
            time.sleep(5)
            
            # Scroll to load all content
            self.scroll_to_bottom()
            
            # Extract image URLs
            self.extract_image_urls()
            
            if not self.image_urls:
                print("No images found on the page")
                return None
            
            # Download images
            downloaded_count = self.download_images()
            
            if downloaded_count > 0:
                # Create zip file
                zip_filename = self.create_zip()
                return zip_filename
            else:
                print("No images were downloaded successfully")
                return None
                
        except Exception as e:
            print(f"Error during scraping: {str(e)}")
            return None
        
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                    print("Browser closed")
                except:
                    pass

def main():
    """Main function"""
    # You can change this URL to any website you want to scrape
    target_url = "https://twenty.com"
    
    print("=" * 60)
    print("Image Scraper for Infinite Scrolling Websites")
    print("=" * 60)
    
    scraper = ImageScraper(target_url)
    zip_file = scraper.scrape()
    
    if zip_file:
        print(f"\n✅ Scraping completed successfully!")
        print(f"📦 Images are saved in: {zip_file}")
        print(f"📁 Individual images are in: {scraper.output_dir}/")
    else:
        print("\n❌ Scraping failed or no images found")

if __name__ == "__main__":
    main()
