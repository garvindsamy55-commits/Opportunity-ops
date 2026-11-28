from bs4 import BeautifulSoup
import re
from typing import Dict, Any, List
import logging

logger = logging.getLogger("opportunityops.utils.text_extractor")

def extract_structured_html(html_content: str) -> Dict[str, Any]:
    """
    Parses HTML content, strips scripts and styles, and extracts key semantic metadata.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    
    # Strip unwanted elements
    for element in soup(["script", "style", "nav", "footer", "noscript", "svg"]):
        element.decompose()
        
    # Title extraction
    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    elif soup.h1:
        title = soup.h1.get_text().strip()
        
    # Meta description
    meta_desc = ""
    desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    if desc_tag and desc_tag.get("content"):
        meta_desc = desc_tag["content"].strip()
        
    # Text content
    text = soup.get_text(separator="\n")
    # Clean whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned_text = "\n".join(lines)
    
    # Identify headings
    headings = [h.get_text().strip() for h in soup.find_all(["h1", "h2", "h3"]) if h.get_text().strip()]
    
    return {
        "title": title,
        "description": meta_desc or (cleaned_text[:300] if cleaned_text else ""),
        "full_text": cleaned_text,
        "headings": headings
    }

def extract_pdf_text(pdf_bytes: bytes) -> str:
    """
    Safely extracts plain text from PDF bytes using PyMuPDF (fitz).
    """
    import fitz # PyMuPDF
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_text = []
    for page in doc:
        pages_text.append(page.get_text())
    doc.close()
    return "\n".join(pages_text)
