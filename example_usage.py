from pdf_to_xml_converter import PDFToXMLConverter
import os

def demo_conversion():
    """Demonstrate PDF to XML conversion"""
    converter = PDFToXMLConverter()
    
    # Get current directory
    current_dir = os.getcwd()
    
    # Find PDF files in current directory
    pdf_files = [f for f in os.listdir(current_dir) if f.endswith('.pdf')]
    
    if not pdf_files:
        print("No PDF files found in current directory")
        return
    
    print(f"Found PDF files: {pdf_files}")
    
    for pdf_file in pdf_files:
        try:
            print(f"\nConverting {pdf_file}...")
            output_file = converter.convert_pdf_to_xml(pdf_file)
            print(f"Successfully converted to: {output_file}")
        except Exception as e:
            print(f"Failed to convert {pdf_file}: {e}")

if __name__ == "__main__":
    demo_conversion()