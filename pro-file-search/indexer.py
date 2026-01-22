import os
import fitz  # PyMuPDF
from pptx import Presentation
import config

def get_files_to_index():
    """Recursively finds all supported files in TARGET_DIRECTORY."""
    supported_exts = ['.pdf', '.ppt', '.pptx', '.txt', '.md']
    files = []
    print(f"Scanning directory: {config.TARGET_DIRECTORY}")
    if not os.path.exists(config.TARGET_DIRECTORY):
        print("Target directory not found!")
        return []
        
    for root, dirs, filenames in os.walk(config.TARGET_DIRECTORY):
        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext in supported_exts:
                files.append(os.path.join(root, filename))
    return files

def read_pdf(path):
    pages_content = []
    try:
        doc = fitz.open(path)
        for i, page in enumerate(doc):
            pages_content.append((page.get_text(), i + 1))
    except Exception as e:
        print(f"Error reading PDF {path}: {e}")
    return pages_content

def read_ppt(path):
    slides_content = []
    try:
        prs = Presentation(path)
        for i, slide in enumerate(prs.slides):
            slide_text = ""
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    slide_text += shape.text + "\n"
            slides_content.append((slide_text, i + 1))
    except Exception as e:
        print(f"Error reading PPT {path}: {e}")
    return slides_content

def read_text_file(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return [(f.read(), 1)] # Text files are always "Page 1"
    except Exception as e:
        print(f"Error reading text file {path}: {e}")
        return []

def load_file_content(path):
    """Dispatcher function. Returns list of (content, )."""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        return read_pdf(path)
    elif ext in ['.ppt', '.pptx']:
        return read_ppt(path)
    elif ext in ['.txt', '.md']:
        return read_text_file(path)
    return []

def recursive_chunking(text, chunk_size=1000, overlap=200):
    """Splits text into chunks respecting paragraphs/sentences."""
    if not text:
        return []
    
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        
        # Should we stop?
        if end >= text_len:
            chunks.append(text[start:])
            break
            
        # Smarter splitting
        # Priority 1: Newline (Paragraph break)
        split_point = -1
        newline_pos = text.rfind('\n', start, end)
        if newline_pos != -1 and newline_pos > start + (chunk_size * 0.5):
            split_point = newline_pos + 1
        
        # Priority 2: Period (Sentence break)
        if split_point == -1:
            period_pos = text.rfind('. ', start, end)
            if period_pos != -1 and period_pos > start + (chunk_size * 0.5):
                split_point = period_pos + 1
        
        # Fallback: Hard cut at space
        if split_point == -1:
            space_pos = text.rfind(' ', start, end)
            if space_pos != -1:
                 split_point = space_pos + 1
            else:
                split_point = end # Force cut

        chunks.append(text[start:split_point])
        start = split_point - overlap # Slight overlap to keep context
        
    return chunks
