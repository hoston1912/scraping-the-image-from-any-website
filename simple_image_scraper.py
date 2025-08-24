#!/usr/bin/env python3
"""
Simple Image Scraper for Websites
This script scrapes images from websites using requests and BeautifulSoup.
"""

import os
import time
import requests
import zipfile
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import re

class SimpleImageScraper:
    def __init__(self, url, output_dir="scraped_images"):
        self.url = url
        self.output_dir = output_dir
        self.scraped_images = set()
        self.image_urls = []
        
        # Create output directory
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def get_page_content(self):
        """Get the page content with proper headers"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        try:
            response = requests.get(self.url, headers=headers, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"Failed to fetch page: {str(e)}")
            return None
    
    def extract_image_urls(self, html_content):
        """Extract all image URLs from the HTML content"""
        print("Extracting image URLs...")
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find all img tags
            img_tags = soup.find_all('img')
            
            for img in img_tags:
                # Check various src attributes
                for attr in ['src', 'data-src', 'data-lazy', 'data-original']:
                    src = img.get(attr)
                    if src:
                        # Convert relative URLs to absolute URLs
                        absolute_url = urljoin(self.url, src)
                        if absolute_url not in self.scraped_images:
                            self.scraped_images.add(absolute_url)
                            self.image_urls.append(absolute_url)
                            break  # Only add once per image
            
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
            
            # Look for images in inline styles
            elements_with_style = soup.find_all(attrs={"style": True})
            for element in elements_with_style:
                style = element.get('style', '')
                bg_images = re.findall(r'background-image:\s*url\(["\']?([^"\')\s]+)["\']?\)', style)
                for bg_img in bg_images:
                    absolute_url = urljoin(self.url, bg_img)
                    if absolute_url not in self.scraped_images:
                        self.scraped_images.add(absolute_url)
                        self.image_urls.append(absolute_url)
            
            # Look for images in CSS files
            link_tags = soup.find_all('link', rel='stylesheet')
            for link in link_tags:
                href = link.get('href')
                if href:
                    css_url = urljoin(self.url, href)
                    try:
                        css_response = requests.get(css_url, timeout=10)
                        if css_response.status_code == 200:
                            css_content = css_response.text
                            # Find background-image URLs in CSS
                            bg_images = re.findall(r'background-image:\s*url\(["\']?([^"\')\s]+)["\']?\)', css_content)
                            for bg_img in bg_images:
                                absolute_url = urljoin(css_url, bg_img)
                                if absolute_url not in self.scraped_images:
                                    self.scraped_images.add(absolute_url)
                                    self.image_urls.append(absolute_url)
                    except:
                        pass  # Skip CSS files that can't be fetched
            
            print(f"Found {len(self.image_urls)} unique images")
            
        except Exception as e:
            print(f"Error extracting image URLs: {str(e)}")
    
    def download_images(self):
        """Download all images"""
        print("Downloading images...")
        
        downloaded_count = 0
        failed_count = 0
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': self.url,
        }
        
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
                response = requests.get(image_url, headers=headers, timeout=30, stream=True)
                response.raise_for_status()
                
                # Check if it's actually an image
                content_type = response.headers.get('content-type', '')
                if not content_type.startswith('image/'):
                    print(f"Skipping {filename} - not an image (content-type: {content_type})")
                    failed_count += 1
                    continue
                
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
            
            # Get page content
            html_content = self.get_page_content()
            if not html_content:
                return None
            
            # Extract image URLs
            self.extract_image_urls(html_content)
            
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

def main():
    """Main function"""
    # You can change this URL to any website you want to scrape
    target_url = "https://twenty.com"
    
    print("=" * 60)
    print("Simple Image Scraper for Websites")
    print("=" * 60)
    
    scraper = SimpleImageScraper(target_url)
    zip_file = scraper.scrape()
    
    if zip_file:
        print(f"\n✅ Scraping completed successfully!")
        print(f"📦 Images are saved in: {zip_file}")
        print(f"📁 Individual images are in: {scraper.output_dir}/")
    else:
        print("\n❌ Scraping failed or no images found")

if __name__ == "__main__":
    main()
