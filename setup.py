#!/usr/bin/env python3
"""
Setup script for VERICUT Documentation Scraper
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="vericut-documentation-scraper",
    version="1.0.0",
    author="Claude Code",
    description="Complete scraper for VERICUT help documentation with PDF generation",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-username/vericut-documentation-scraper",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Internet :: WWW/HTTP :: Indexing/Search",
        "Topic :: Software Development :: Documentation",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "vericut-scraper=vericut_complete_final:main",
        ],
    },
    keywords="vericut, documentation, scraper, pdf, automation, playwright",
    project_urls={
        "Bug Reports": "https://github.com/your-username/vericut-documentation-scraper/issues",
        "Source": "https://github.com/your-username/vericut-documentation-scraper",
    },
)