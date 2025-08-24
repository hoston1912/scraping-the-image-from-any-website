# Image Scraper for Infinite Scrolling Websites

This script scrapes all images from websites that use infinite scrolling or dynamic content loading.

## Features

- ✅ Handles infinite scrolling and dynamic content
- ✅ Extracts images from both `<img>` tags and CSS background images
- ✅ Downloads all images to a local directory
- ✅ Creates a zip file containing all scraped images
- ✅ Handles relative and absolute URLs
- ✅ Robust error handling and retry logic

## Requirements

- Python 3.7+
- Chrome browser installed
- Internet connection

## Installation

1. Install the required Python packages:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage
```bash
python image_scraper.py
```

This will scrape images from Twenty.com by default.

### Custom Website
To scrape images from a different website, edit the `target_url` variable in the `main()` function:

```python
target_url = "https://your-website.com"
```

### Programmatic Usage
```python
from image_scraper import ImageScraper

scraper = ImageScraper("https://example.com")
zip_file = scraper.scrape()
```

## Output

- **Individual images**: Saved in `scraped_images/` directory
- **Zip file**: Contains all images with timestamp (e.g., `scraped_images_1703123456.zip`)

## How It Works

1. **Setup**: Initializes Chrome WebDriver in headless mode
2. **Navigation**: Loads the target website
3. **Scrolling**: Automatically scrolls to the bottom to trigger infinite loading
4. **Extraction**: Parses the page to find all image URLs
5. **Download**: Downloads all images to local storage
6. **Packaging**: Creates a zip file containing all images

## Customization

### Adjust Scrolling Behavior
Modify the `max_scrolls` parameter in the `scroll_to_bottom()` method:

```python
self.scroll_to_bottom(max_scrolls=100)  # More scrolls for longer pages
```

### Change Output Directory
```python
scraper = ImageScraper(url, output_dir="my_images")
```

### Modify Wait Times
Adjust the sleep durations in the script for faster or slower scraping:

```python
time.sleep(2)  # Wait between scrolls
time.sleep(5)  # Wait after page load
```

## Troubleshooting

### Chrome Driver Issues
The script automatically downloads the appropriate Chrome driver. If you encounter issues:
- Ensure Chrome browser is installed
- Check your internet connection
- Try running without headless mode (remove `--headless` option)

### Memory Issues
For very long pages, you might need to increase the scroll limit or add memory management.

### Network Issues
The script includes timeout handling and will skip images that fail to download.

## Legal Notice

⚠️ **Important**: Only scrape images from websites you own or have permission to scrape. Respect robots.txt files and website terms of service. This tool is for educational and legitimate use only.

## License

This script is provided as-is for educational purposes. Use responsibly and in accordance with applicable laws and website terms of service.
