#!/usr/bin/env python3
"""
Final Complete VERICUT Documentation Scraper
Efficiently scrapes ALL links from the main navigation page
"""

import os
import json
import time
import re
from pathlib import Path
from typing import List, Dict, Optional, Set
from urllib.parse import urljoin, urlparse
import logging
from datetime import datetime
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import requests
from tqdm import tqdm

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('final_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class VericutFinalScraper:
    """Complete scraper that gets ALL navigation links efficiently"""
    
    def __init__(self, 
                 nav_url: str = "https://help95.cgtech.com/hhelp/icam_help_library/english/pp/index.html",
                 base_url: str = "https://help95.cgtech.com/hhelp/icam_help_library/english/pp/",
                 output_dir: str = "vericut_final",
                 delay: float = 0.8):
        """
        Initialize the final scraper.
        
        Args:
            nav_url: Navigation page URL
            base_url: Base URL for relative links
            output_dir: Directory to save all content
            delay: Delay between page requests
        """
        self.nav_url = nav_url
        self.base_url = base_url
        self.output_dir = Path(output_dir)
        self.delay = delay
        
        # Create comprehensive output structure
        self.output_dir.mkdir(exist_ok=True)
        (self.output_dir / "html_pages").mkdir(exist_ok=True)
        (self.output_dir / "text_content").mkdir(exist_ok=True)
        (self.output_dir / "pdfs").mkdir(exist_ok=True)
        (self.output_dir / "screenshots").mkdir(exist_ok=True)
        (self.output_dir / "metadata").mkdir(exist_ok=True)
        
        # Track all discovered URLs and content
        self.all_urls: Set[str] = set()
        self.scraped_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()
        
        # Progress tracking
        self.progress_file = self.output_dir / "final_progress.json"
        self.load_progress()
    
    def load_progress(self):
        """Load previous progress"""
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r') as f:
                    data = json.load(f)
                    self.all_urls = set(data.get('all_urls', []))
                    self.scraped_urls = set(data.get('scraped_urls', []))
                    self.failed_urls = set(data.get('failed_urls', []))
                logger.info(f"Loaded progress: {len(self.scraped_urls)} scraped, {len(self.failed_urls)} failed")
            except Exception as e:
                logger.warning(f"Could not load progress: {e}")
    
    def save_progress(self):
        """Save current progress"""
        try:
            with open(self.progress_file, 'w') as f:
                json.dump({
                    'all_urls': list(self.all_urls),
                    'scraped_urls': list(self.scraped_urls),
                    'failed_urls': list(self.failed_urls),
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save progress: {e}")
    
    def get_all_navigation_links(self) -> List[str]:
        """
        Efficiently get ALL links from the navigation page using direct HTTP request
        """
        logger.info(f"Fetching all links from navigation: {self.nav_url}")
        
        try:
            # Use requests to get the navigation page
            session = requests.Session()
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            
            response = session.get(self.nav_url, timeout=30)
            response.raise_for_status()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find ALL links
            all_links = soup.find_all('a', href=True)
            logger.info(f"Found {len(all_links)} total links in navigation")
            
            # Process all links
            doc_urls = set()
            
            for link in all_links:
                href = link.get('href', '').strip()
                
                # Skip empty, javascript, and fragment-only links
                if not href or href.startswith('javascript:') or href == '#':
                    continue
                
                # Convert relative URLs to absolute
                if not href.startswith('http'):
                    absolute_url = urljoin(self.base_url, href)
                else:
                    absolute_url = href
                
                # Only include HTML/HTM files and valid URLs
                if ('.html' in absolute_url or '.htm' in absolute_url) and 'help95.cgtech.com' in absolute_url:
                    # Remove fragments for unique page identification, but keep them for full content
                    clean_url = absolute_url.split('#')[0]
                    doc_urls.add(absolute_url)  # Keep original with fragments
                    doc_urls.add(clean_url)     # Also add without fragments
            
            # Convert to sorted list and remove duplicates
            unique_urls = sorted(list(doc_urls))
            
            logger.info(f"Processed to {len(unique_urls)} unique documentation URLs")
            
            # Show sample URLs
            if unique_urls:
                logger.info("\nSample URLs found:")
                for url in unique_urls[:10]:
                    logger.info(f"  - {url}")
            
            # Save the discovered URLs for reference
            urls_file = self.output_dir / "discovered_urls.json"
            with open(urls_file, 'w') as f:
                json.dump({
                    'navigation_url': self.nav_url,
                    'total_links_found': len(all_links),
                    'unique_doc_urls': len(unique_urls),
                    'discovered_at': datetime.now().isoformat(),
                    'urls': unique_urls
                }, f, indent=2)
            
            logger.info(f"Saved URL list to: {urls_file}")
            return unique_urls
            
        except Exception as e:
            logger.error(f"Failed to get navigation links: {e}")
            return []
    
    def clean_filename(self, url: str) -> str:
        """Generate a clean filename from URL"""
        parsed = urlparse(url)
        
        # Use the path part
        path = parsed.path
        
        # Remove leading slash and replace other slashes
        filename = path.lstrip('/').replace('/', '_')
        
        # Remove file extensions for our naming
        filename = filename.replace('.html', '').replace('.htm', '')
        
        # Handle fragments/anchors
        if parsed.fragment:
            filename += f"__{parsed.fragment}"
        
        # Ensure we have a filename
        if not filename or filename == '_':
            filename = 'index'
        
        # Replace problematic characters
        filename = re.sub(r'[<>:"|?*]', '_', filename)
        filename = re.sub(r'[#%]', '_', filename)
        
        return filename
    
    def scrape_page_with_browser(self, url: str, browser, page) -> Optional[Dict]:
        """
        Scrape a single page using browser automation for complete rendering
        """
        try:
            logger.debug(f"Scraping: {url}")
            
            # Navigate to page
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            page.wait_for_timeout(1500)  # Wait for any dynamic content
            
            # Extract comprehensive data
            title = page.title()
            html_content = page.content()
            text_content = page.inner_text('body')
            
            # Generate safe filename
            filename = self.clean_filename(url)
            
            # Create page data
            page_data = {
                'url': url,
                'title': title,
                'filename': filename,
                'scraped_at': datetime.now().isoformat(),
                'text_length': len(text_content),
                'html_length': len(html_content)
            }
            
            # Save HTML file
            html_path = self.output_dir / "html_pages" / f"{filename}.html"
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            # Save text file with metadata
            text_path = self.output_dir / "text_content" / f"{filename}.txt"
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(f"URL: {url}\n")
                f.write(f"Title: {title}\n")
                f.write(f"Scraped: {page_data['scraped_at']}\n")
                f.write("=" * 80 + "\n\n")
                f.write(text_content)
            
            # Save metadata
            metadata_path = self.output_dir / "metadata" / f"{filename}.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(page_data, f, indent=2)
            
            # Generate PDF
            try:
                pdf_path = self.output_dir / "pdfs" / f"{filename}.pdf"
                page.pdf(
                    path=str(pdf_path),
                    format='A4',
                    print_background=True,
                    margin={'top': '20mm', 'bottom': '20mm', 'left': '15mm', 'right': '15mm'}
                )
            except Exception as e:
                logger.debug(f"Could not generate PDF for {url}: {e}")
            
            # Take screenshot (smaller resolution to save space)
            try:
                screenshot_path = self.output_dir / "screenshots" / f"{filename}.png"
                page.screenshot(path=str(screenshot_path), full_page=True)
            except Exception as e:
                logger.debug(f"Could not take screenshot for {url}: {e}")
            
            return page_data
            
        except Exception as e:
            logger.error(f"Failed to scrape {url}: {e}")
            return None
    
    def run_complete_scrape(self, resume: bool = True, max_pages: Optional[int] = None):
        """
        Run the complete scraping process
        """
        logger.info("Starting final complete VERICUT documentation scraper...")
        
        # Step 1: Get all URLs from navigation
        if not resume or not self.all_urls:
            all_urls = self.get_all_navigation_links()
            self.all_urls.update(all_urls)
        else:
            all_urls = list(self.all_urls)
            logger.info(f"Using {len(all_urls)} previously discovered URLs")
        
        if not all_urls:
            logger.error("No URLs found to scrape!")
            return
        
        # Step 2: Filter URLs to process
        if resume:
            urls_to_process = [url for url in all_urls if url not in self.scraped_urls and url not in self.failed_urls]
            logger.info(f"Resuming: {len(self.scraped_urls)} already processed")
        else:
            urls_to_process = all_urls
            self.scraped_urls.clear()
            self.failed_urls.clear()
        
        if max_pages:
            urls_to_process = urls_to_process[:max_pages]
            logger.info(f"Limited to {max_pages} pages")
        
        logger.info(f"Will scrape {len(urls_to_process)} pages")
        
        # Step 3: Scrape all pages
        success_count = 0
        fail_count = 0
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Set a reasonable viewport
            page.set_viewport_size({"width": 1920, "height": 1080})
            
            with tqdm(total=len(urls_to_process), desc="Scraping documentation") as pbar:
                for i, url in enumerate(urls_to_process):
                    page_data = self.scrape_page_with_browser(url, browser, page)
                    
                    if page_data:
                        self.scraped_urls.add(url)
                        success_count += 1
                        pbar.set_description(f"✓ {page_data['filename'][:30]}")
                    else:
                        self.failed_urls.add(url)
                        fail_count += 1
                        pbar.set_description(f"✗ Failed: {url.split('/')[-1][:30]}")
                    
                    # Save progress every 25 pages
                    if (i + 1) % 25 == 0:
                        self.save_progress()
                        logger.info(f"Progress saved: {success_count} success, {fail_count} failed")
                    
                    pbar.update(1)
                    time.sleep(self.delay)
            
            browser.close()
        
        # Step 4: Create consolidated outputs
        self.create_consolidated_outputs()
        
        # Final progress save
        self.save_progress()
        
        # Print summary
        self.print_summary()
    
    def create_consolidated_outputs(self):
        """Create consolidated outputs for AI/RAG ingestion"""
        logger.info("Creating consolidated outputs...")
        
        # Create JSONL file
        jsonl_path = self.output_dir / "all_vericut_documentation.jsonl"
        markdown_path = self.output_dir / "all_vericut_documentation.md"
        
        text_files = sorted((self.output_dir / "text_content").glob("*.txt"))
        
        with open(jsonl_path, 'w', encoding='utf-8') as jsonl_file, \
             open(markdown_path, 'w', encoding='utf-8') as md_file:
            
            md_file.write("# Complete VERICUT Documentation Archive\n\n")
            md_file.write(f"Generated: {datetime.now().isoformat()}\n")
            md_file.write(f"Total documents: {len(text_files)}\n")
            md_file.write(f"Navigation source: {self.nav_url}\n\n")
            md_file.write("---\n\n")
            
            for text_file in text_files:
                # Read content
                with open(text_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Read metadata
                metadata_file = self.output_dir / "metadata" / f"{text_file.stem}.json"
                if metadata_file.exists():
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                else:
                    metadata = {'filename': text_file.stem}
                
                # Write to JSONL
                doc_data = {
                    'id': text_file.stem,
                    'content': content,
                    'metadata': metadata
                }
                jsonl_file.write(json.dumps(doc_data) + '\n')
                
                # Write to markdown
                title = metadata.get('title', text_file.stem)
                md_file.write(f"## {title}\n\n")
                md_file.write(f"**Source:** {metadata.get('url', 'Unknown')}\n\n")
                md_file.write(content)
                md_file.write("\n\n---\n\n")
        
        # Create index HTML
        self.create_index_html()
        
        logger.info(f"Created consolidated outputs:")
        logger.info(f"  - JSONL: {jsonl_path}")
        logger.info(f"  - Markdown: {markdown_path}")
    
    def create_index_html(self):
        """Create an HTML index for easy browsing"""
        index_path = self.output_dir / "index.html"
        
        # Get all files
        text_files = list((self.output_dir / "text_content").glob("*.txt"))
        pdf_files = list((self.output_dir / "pdfs").glob("*.pdf"))
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Complete VERICUT Documentation Archive</title>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        .summary {{ 
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); 
            padding: 20px; 
            border-radius: 8px; 
            margin: 20px 0; 
            border-left: 5px solid #007acc;
        }}
        .doc-list {{ list-style: none; padding: 0; }}
        .doc-item {{ 
            margin: 15px 0; 
            padding: 15px; 
            background: #ffffff; 
            border-radius: 8px;
            border: 1px solid #dee2e6;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .doc-item h3 {{ margin: 0 0 10px 0; color: #2c3e50; }}
        .doc-links a {{ 
            margin-right: 15px; 
            padding: 5px 12px;
            text-decoration: none; 
            border-radius: 4px;
            display: inline-block;
            font-size: 0.9em;
            font-weight: 500;
        }}
        .doc-links a:hover {{ transform: translateY(-1px); }}
        .text-link {{ background: #e3f2fd; color: #1565c0; }}
        .pdf-link {{ background: #fce4ec; color: #c2185b; }}
        .html-link {{ background: #e8f5e8; color: #2e7d32; }}
        .stats {{ display: flex; justify-content: space-between; flex-wrap: wrap; }}
        .stat-item {{ text-align: center; margin: 10px; }}
        .stat-number {{ font-size: 2em; font-weight: bold; color: #007acc; }}
        .source-link {{ font-size: 0.8em; color: #6c757d; word-break: break-all; }}
        .filter-box {{ 
            margin: 20px 0; 
            padding: 10px; 
            background: #f8f9fa; 
            border-radius: 5px; 
        }}
        .filter-box input {{ 
            width: 100%; 
            padding: 8px; 
            border: 1px solid #ced4da; 
            border-radius: 4px; 
        }}
    </style>
    <script>
        function filterDocs() {{
            const filter = document.getElementById('searchFilter').value.toLowerCase();
            const items = document.querySelectorAll('.doc-item');
            
            items.forEach(item => {{
                const text = item.textContent.toLowerCase();
                item.style.display = text.includes(filter) ? 'block' : 'none';
            }});
        }}
    </script>
</head>
<body>
    <h1>🔧 Complete VERICUT Documentation Archive</h1>
    
    <div class="summary">
        <h2>📊 Archive Summary</h2>
        <div class="stats">
            <div class="stat-item">
                <div class="stat-number">{len(text_files)}</div>
                <div>Documents</div>
            </div>
            <div class="stat-item">
                <div class="stat-number">{len(pdf_files)}</div>
                <div>PDFs</div>
            </div>
            <div class="stat-item">
                <div class="stat-number">{len(self.scraped_urls)}</div>
                <div>URLs Scraped</div>
            </div>
        </div>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>Navigation Source:</strong> <a href="{self.nav_url}" target="_blank">{self.nav_url}</a></p>
    </div>
    
    <div class="filter-box">
        <input type="text" id="searchFilter" placeholder="🔍 Search documentation..." onkeyup="filterDocs()">
    </div>
    
    <h2>📚 Documentation Files</h2>
    <ul class="doc-list">
"""
        
        for text_file in sorted(text_files):
            stem = text_file.stem
            
            # Check for corresponding files
            pdf_file = self.output_dir / "pdfs" / f"{stem}.pdf"
            html_file = self.output_dir / "html_pages" / f"{stem}.html"
            
            # Read metadata for title
            metadata_file = self.output_dir / "metadata" / f"{stem}.json"
            title = stem.replace('_', ' ').title()
            url = ""
            
            if metadata_file.exists():
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                        title = metadata.get('title', title)
                        url = metadata.get('url', '')
                except:
                    pass
            
            html_content += f"""
        <li class="doc-item">
            <h3>{title}</h3>
            {f'<div class="source-link">Source: <a href="{url}" target="_blank">{url}</a></div>' if url else ''}
            <div class="doc-links">
                <a href="text_content/{stem}.txt" class="text-link">📄 Text</a>
                {f'<a href="pdfs/{stem}.pdf" class="pdf-link" target="_blank">📁 PDF</a>' if pdf_file.exists() else ''}
                {f'<a href="html_pages/{stem}.html" class="html-link" target="_blank">🌐 HTML</a>' if html_file.exists() else ''}
            </div>
        </li>
"""
        
        html_content += """
    </ul>
</body>
</html>
"""
        
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Created browsable index: {index_path}")
    
    def print_summary(self):
        """Print final summary"""
        text_files = list((self.output_dir / "text_content").glob("*.txt"))
        pdf_files = list((self.output_dir / "pdfs").glob("*.pdf"))
        
        total_text_size = sum(f.stat().st_size for f in text_files) / 1024 / 1024 if text_files else 0
        
        logger.info("\n" + "="*70)
        logger.info("🎉 FINAL COMPLETE SCRAPING FINISHED!")
        logger.info(f"📊 URLs discovered: {len(self.all_urls)}")
        logger.info(f"✅ Pages scraped: {len(self.scraped_urls)}")
        logger.info(f"❌ Failed: {len(self.failed_urls)}")
        logger.info(f"📁 PDFs generated: {len(pdf_files)}")
        logger.info(f"📄 Text size: {total_text_size:.2f} MB")
        logger.info(f"📂 Output directory: {self.output_dir.absolute()}")
        logger.info("🌐 Open index.html to browse all content")
        logger.info("="*70)


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Final complete VERICUT documentation scraper")
    parser.add_argument('--output-dir', default="vericut_final", help="Output directory")
    parser.add_argument('--delay', type=float, default=0.8, help="Delay between requests")
    parser.add_argument('--no-resume', action='store_true', help="Start fresh")
    parser.add_argument('--max-pages', type=int, help="Limit number of pages")
    parser.add_argument('--nav-url', 
                       default="https://help95.cgtech.com/hhelp/icam_help_library/english/pp/index.html",
                       help="Navigation page URL")
    
    args = parser.parse_args()
    
    # Ensure Playwright is installed
    logger.info("Ensuring Playwright browsers are installed...")
    os.system("python -m playwright install chromium")
    
    scraper = VericutFinalScraper(
        nav_url=args.nav_url,
        output_dir=args.output_dir,
        delay=args.delay
    )
    
    scraper.run_complete_scrape(
        resume=not args.no_resume,
        max_pages=args.max_pages
    )


if __name__ == "__main__":
    main()