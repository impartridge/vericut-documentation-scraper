# 🔧 VERICUT Documentation Scraper

A comprehensive Python scraper for extracting **ALL** VERICUT help documentation for use with AI/LLM/RAG systems. Discovers nested/dynamic content and generates high-quality PDFs.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Playwright](https://img.shields.io/badge/Playwright-Automated-red.svg)](https://playwright.dev/)

**✅ Successfully discovers and scrapes 649+ unique VERICUT documentation pages**

## 🚀 Key Features

- **🔍 Complete Discovery**: Finds ALL 649+ documentation pages including nested/dynamic content
- **📄 PDF Generation**: High-quality PDFs with proper formatting, headers, and page numbers  
- **🎯 Smart Navigation**: Handles complex frameset structures and dynamic JavaScript content
- **💾 Multiple Formats**: Exports as HTML, clean text, PDF, JSONL, and consolidated markdown
- **🤖 AI/RAG Ready**: Optimized output formats for vector databases and LLM ingestion
- **⏸️ Resume Capability**: Progress tracking allows resuming interrupted scraping sessions
- **📊 Comprehensive**: Includes metadata, screenshots, and browsable HTML index
- **🛡️ Robust**: Error handling with detailed logging and retry mechanisms

## Installation

```bash
# Install required packages
pip install -r requirements.txt

# For PDF generation with Playwright (recommended):
playwright install chromium

# For PDF generation with wkhtmltopdf (alternative):
# Download and install from: https://wkhtmltopdf.org/downloads.html
```

## Quick Start

### 1. Test the Scraper

First, verify everything is working:

```bash
python test_scraper.py
```

This will:
- Test connectivity to the VERICUT help site
- Verify the scraper can parse navigation
- Perform a mini scrape of 3 pages

### 2. Run the Full Scraper

```bash
# Basic usage (scrapes all documentation)
python vericut_scraper.py

# With custom settings
python vericut_scraper.py --delay 1.0 --output-dir my_docs

# Start fresh (ignore previous progress)
python vericut_scraper.py --no-resume
```

### 3. Run the Complete Scraper (RECOMMENDED)

**The final complete scraper finds ALL 649+ pages:**

```bash
# Test with 10 pages first
python vericut_complete_final.py --max-pages 10

# Full scrape (649+ pages - takes ~2-3 hours)
python vericut_complete_final.py

# Custom settings
python vericut_complete_final.py --delay 0.5 --output-dir my_vericut_docs
```

### 4. Prepare for RAG (Optional)

After scraping, prepare the documents for RAG systems:

```bash
# Basic chunking
python rag_preprocessor.py

# Semantic chunking (preserves document structure)
python rag_preprocessor.py --semantic

# Custom chunk size
python rag_preprocessor.py --chunk-size 500 --chunk-overlap 100
```

## Output Structure

```
vericut_docs/
├── raw_html/           # Original HTML files
├── clean_text/         # Cleaned text with metadata headers
├── metadata/           # JSON metadata for each document
├── all_documents.jsonl # All docs in JSONL format
├── all_documents.md    # Consolidated markdown file
└── progress.json       # Scraping progress tracker

vericut_pdfs/          # (After PDF generation)
├── pdfs/              # Individual PDF files for each page
├── screenshots/       # Full-page screenshots (PNG)
├── index.html         # Browsable index of all PDFs
└── pdf_progress.json  # PDF generation progress tracker

rag_output/            # (After preprocessing)
├── chunks.jsonl       # Document chunks for vector DB
├── chunks.json        # Chunks in JSON array format
├── chunks_summary.csv # Summary statistics
└── processing_summary.json
```

## Command Line Options

### vericut_scraper.py

- `--base-url`: Base URL for documentation (default: VERICUT help site)
- `--output-dir`: Output directory (default: `vericut_docs`)
- `--delay`: Delay between requests in seconds (default: 0.5)
- `--no-resume`: Start fresh instead of resuming

### vericut_pdf_scraper.py

- `--base-url`: Base URL for documentation (default: VERICUT help site)
- `--output-dir`: Output directory (default: `vericut_pdfs`)
- `--delay`: Delay between pages in seconds (default: 1.0)
- `--no-resume`: Start fresh instead of resuming
- `--max-pages`: Maximum number of pages to process (for testing)
- `--use-wkhtmltopdf`: Use wkhtmltopdf instead of Playwright

### rag_preprocessor.py

- `--input-dir`: Directory with scraped docs (default: `vericut_docs`)
- `--output-dir`: Output directory (default: `rag_output`)
- `--chunk-size`: Target chunk size in words (default: 1000)
- `--chunk-overlap`: Overlap between chunks (default: 200)
- `--semantic`: Use semantic chunking based on document structure

## Usage Examples

### Basic Scraping
```python
from vericut_scraper import VericutScraper

scraper = VericutScraper()
scraper.run()
```

### Custom Configuration
```python
scraper = VericutScraper(
    base_url="https://help95.cgtech.com/hhelp/icam_help_library/english/",
    output_dir="my_docs",
    delay=1.0  # Be more respectful with longer delays
)
scraper.run(resume=True)
```

### RAG Preprocessing
```python
from rag_preprocessor import RAGPreprocessor

preprocessor = RAGPreprocessor(
    input_dir="vericut_docs",
    chunk_size=800,
    chunk_overlap=150
)
preprocessor.process_documents(use_semantic_chunking=True)
```

## Progress Tracking

The scraper automatically saves progress to `progress.json`. If interrupted:
- Simply run the scraper again - it will resume from where it left off
- Use `--no-resume` to start fresh
- Progress is saved every 10 pages

## Logging

All operations are logged to:
- Console output (INFO level)
- `scraper.log` file (detailed logging)

## Performance Considerations

- Default delay: 0.5 seconds between requests
- Approximately 2-3 pages per second with default settings
- Full documentation set (~500-1000 pages): 5-15 minutes
- Uses connection pooling for efficiency

## Troubleshooting

### Connection Errors
- Check internet connectivity
- Verify the VERICUT help site is accessible
- Try increasing the delay parameter

### Memory Issues
- The scraper processes one page at a time
- For very large documentation sets, monitor disk space

### Resume Not Working
- Check `progress.json` is not corrupted
- Delete `progress.json` to start fresh

## License

This scraper is provided as-is for educational and archival purposes. Ensure you comply with the website's terms of service and robots.txt.