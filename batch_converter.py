import os
import sys
from pathlib import Path
from pdf_to_xml_converter import PDFToXMLConverter
import logging

def batch_convert_pdfs(input_dir, output_dir=None):
    """Convert all PDF files in a directory to XML"""
    input_path = Path(input_dir)
    if not input_path.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")
    
    if output_dir is None:
        output_dir = input_path / "xml_output"
    
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    converter = PDFToXMLConverter()
    pdf_files = list(input_path.glob("*.pdf"))
    
    if not pdf_files:
        print("No PDF files found in the directory")
        return
    
    print(f"Found {len(pdf_files)} PDF files to convert")
    
    successful = 0
    failed = 0
    
    for pdf_file in pdf_files:
        try:
            output_file = output_path / f"{pdf_file.stem}.xml"
            converter.convert_pdf_to_xml(pdf_file, output_file)
            print(f"✓ Converted: {pdf_file.name}")
            successful += 1
        except Exception as e:
            print(f"✗ Failed: {pdf_file.name} - {e}")
            failed += 1
    
    print(f"\nConversion complete: {successful} successful, {failed} failed")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python batch_converter.py <input_directory> [output_directory]")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        batch_convert_pdfs(input_dir, output_dir)
    except Exception as e:
        print(f"Batch conversion failed: {e}")
        sys.exit(1)