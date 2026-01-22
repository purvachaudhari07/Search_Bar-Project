import os
import webbrowser
import pathlib
import time

# Create a dummy PDF with multiple pages to test
import fitz
doc = fitz.open()
for i in range(10):
    page = doc.new_page()
    page.insert_text((50, 50), f"This is Page {i+1}", fontsize=20)
doc.save("test_pages.pdf")
doc.close()

abs_path = os.path.abspath("test_pages.pdf")
uri = pathlib.Path(abs_path).as_uri()

print(f"Testing PDF: {abs_path}")
print("Trying to open at Page 4...")

# Method 1: webbrowser with fragment
print(f"Method 1: webbrowser.open('{uri}#page=4')")
webbrowser.open(f"{uri}#page=4")

