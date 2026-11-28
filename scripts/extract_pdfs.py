"""
Extract legal PDFs to text files with page markers.
"""
from pypdf import PdfReader
from pathlib import Path

sources_dir = Path("knowledge/sources")
text_dir = sources_dir / "text"
text_dir.mkdir(exist_ok=True)

pdf_files = [
    "labour-law-33-2021.pdf",
    "exec-regs-cabinet-1-2022.pdf",
    "wps-ministerial-resolution-340-2026.pdf"
]

for pdf_file in pdf_files:
    pdf_path = sources_dir / pdf_file
    txt_file = text_dir / pdf_file.replace(".pdf", ".txt")
    
    print(f"Extracting {pdf_file}...")
    
    reader = PdfReader(pdf_path)
    
    with open(txt_file, "w", encoding="utf-8") as f:
        f.write(f"# Extracted from {pdf_file}\n")
        f.write(f"# Total pages: {len(reader.pages)}\n\n")
        
        for page_num, page in enumerate(reader.pages, start=1):
            f.write(f"\n{'='*80}\n")
            f.write(f"PAGE {page_num}\n")
            f.write(f"{'='*80}\n\n")
            
            text = page.extract_text()
            f.write(text)
            f.write("\n")
    
    print(f"  → Saved to {txt_file}")

print("\n✅ All PDFs extracted successfully")
