#!/usr/bin/env python3
"""
UPJS Kosice Scraper — Extracts subject data from locally saved HTML pages.

Parses the HTML files in kosice_urls/ (saved from the UPJS study programme portal)
to extract English subject names and their direct course page URLs.

Output: upjs_links_master.json
"""

import json
import os
from bs4 import BeautifulSoup

HTML_DIR = "kosice_urls"

# Files to parse: (filename, label)
HTML_FILES = [
    ("Study programme register of UPJŠ.html",         "Informatika (Bc.)"),
    ("Study programme register of UPJŠ_erasmus.html", "Erasmus PF"),
]


def extract_courses(html_path):
    """Parse an HTML page and extract course names + URLs."""
    with open(html_path, encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')

    course_links = [a for a in soup.find_all('a') if '/course/' in a.get('href', '')]
    
    subjects = {}
    for a in course_links:
        href = a['href']
        text = a.get_text(strip=True)
        
        # Skip entries that look like subject codes (e.g. "ÚINF/PAZ1a/15")
        if '/' in text and text[0] != 'h':
            continue
        
        # Skip empty texts
        if not text:
            continue
            
        subjects[text] = href
    
    return subjects


def main():
    all_subjects = {}

    for filename, label in HTML_FILES:
        path = os.path.join(HTML_DIR, filename)
        if not os.path.exists(path):
            print(f"  ❌ File not found: {path}")
            continue

        print(f"📘 Parsing: {label} ({filename})...")
        subjects = extract_courses(path)
        print(f"  ✅ Found {len(subjects)} subjects")

        for name, url in subjects.items():
            key = name.lower().strip()
            all_subjects[key] = {
                "name": name,
                "url": url,
                "source": label,
            }

    # Save master JSON
    output_path = "upjs_links_master.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(all_subjects, f, ensure_ascii=False, indent=2)

    print(f"\n🚀 Saved {len(all_subjects)} subjects → {output_path}")


if __name__ == "__main__":
    main()
