import os
import sys
import logging
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.dom import minidom
import PyPDF2
import pdfplumber
import pandas as pd

try:
    import camelot
    CAMELOT_AVAILABLE = True
except ImportError:
    CAMELOT_AVAILABLE = False
    print("Warning: camelot-py not available. Table extraction will be limited.")

try:
    import tabula
    # Test if Java is available
    import subprocess
    subprocess.run(['java', '-version'], capture_output=True, check=True)
    TABULA_AVAILABLE = True
except (ImportError, subprocess.CalledProcessError, FileNotFoundError):
    TABULA_AVAILABLE = False
    print("Warning: tabula-py or Java not available. Alternative table extraction will be used.")

class PDFToXMLConverter:
    def __init__(self, log_level=logging.INFO):
        logging.basicConfig(level=log_level)
        self.logger = logging.getLogger(__name__)
    
    def extract_text_pypdf2(self, pdf_path):
        """Extract text using PyPDF2 - basic text extraction"""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text_content = []
                
                for page_num, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text.strip():
                        text_content.append({
                            'page': page_num + 1,
                            'text': page_text.strip()
                        })
                
                return text_content
        except Exception as e:
            self.logger.error(f"PyPDF2 extraction failed: {e}")
            return []
    
    def extract_text_pdfplumber(self, pdf_path):
        """Extract text using pdfplumber - better text and table handling"""
        try:
            content = []
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_data = {'page': page_num + 1, 'text': '', 'tables': []}
                    
                    # Extract text
                    text = page.extract_text()
                    if text:
                        page_data['text'] = text.strip()
                    
                    # Extract tables
                    tables = page.extract_tables()
                    if tables:
                        for table_idx, table in enumerate(tables):
                            if table:
                                page_data['tables'].append({
                                    'table_id': table_idx + 1,
                                    'data': table
                                })
                    
                    content.append(page_data)
            
            return content
        except Exception as e:
            self.logger.error(f"pdfplumber extraction failed: {e}")
            return []
    
    def extract_tables_camelot(self, pdf_path):
        """Extract tables using camelot - advanced table detection"""
        if not CAMELOT_AVAILABLE:
            return {}
        
        try:
            tables_by_page = {}
            tables = camelot.read_pdf(pdf_path, pages='all', flavor='lattice')
            
            if not tables:
                tables = camelot.read_pdf(pdf_path, pages='all', flavor='stream')
            
            for table in tables:
                page_num = table.page
                if page_num not in tables_by_page:
                    tables_by_page[page_num] = []
                
                tables_by_page[page_num].append({
                    'accuracy': table.accuracy,
                    'data': table.df.values.tolist()
                })
            
            return tables_by_page
        except Exception as e:
            self.logger.error(f"Camelot extraction failed: {e}")
            return {}
    
    def extract_tables_tabula(self, pdf_path):
        """Extract tables using tabula - alternative table extraction"""
        if not TABULA_AVAILABLE:
            return {}
        
        try:
            tables_by_page = {}
            dfs = tabula.read_pdf(pdf_path, pages='all', multiple_tables=True)
            
            for i, df in enumerate(dfs):
                if not df.empty:
                    page_num = i + 1  # Approximate page mapping
                    if page_num not in tables_by_page:
                        tables_by_page[page_num] = []
                    
                    tables_by_page[page_num].append({
                        'data': df.values.tolist()
                    })
            
            return tables_by_page
        except Exception as e:
            self.logger.error(f"Tabula extraction failed: {e}")
            return {}
    
    def merge_content(self, pdfplumber_content, camelot_tables, tabula_tables):
        """Merge content from different extraction methods"""
        merged_content = []
        
        for page_data in pdfplumber_content:
            page_num = page_data['page']
            merged_page = {
                'page': page_num,
                'text': page_data.get('text', ''),
                'tables': []
            }
            
            # Add pdfplumber tables
            if 'tables' in page_data:
                merged_page['tables'].extend(page_data['tables'])
            
            # Add camelot tables
            if page_num in camelot_tables:
                for table in camelot_tables[page_num]:
                    merged_page['tables'].append({
                        'source': 'camelot',
                        'accuracy': table.get('accuracy', 0),
                        'data': table['data']
                    })
            
            # Add tabula tables if no other tables found
            if not merged_page['tables'] and page_num in tabula_tables:
                for table in tabula_tables[page_num]:
                    merged_page['tables'].append({
                        'source': 'tabula',
                        'data': table['data']
                    })
            
            merged_content.append(merged_page)
        
        return merged_content
    
    def create_xml(self, content, pdf_filename):
        """Create XML structure from extracted content"""
        root = ET.Element("document")
        root.set("source", pdf_filename)
        root.set("pages", str(len(content)))
        
        for page_data in content:
            page_elem = ET.SubElement(root, "page")
            page_elem.set("number", str(page_data['page']))
            
            # Add text content
            if page_data.get('text'):
                text_elem = ET.SubElement(page_elem, "text")
                text_elem.text = page_data['text']
            
            # Add tables
            if page_data.get('tables'):
                tables_elem = ET.SubElement(page_elem, "tables")
                tables_elem.set("count", str(len(page_data['tables'])))
                
                for table_idx, table in enumerate(page_data['tables']):
                    table_elem = ET.SubElement(tables_elem, "table")
                    table_elem.set("id", str(table_idx + 1))
                    
                    if 'source' in table:
                        table_elem.set("source", table['source'])
                    if 'accuracy' in table:
                        table_elem.set("accuracy", str(table['accuracy']))
                    
                    # Add table rows
                    for row_idx, row in enumerate(table['data']):
                        row_elem = ET.SubElement(table_elem, "row")
                        row_elem.set("index", str(row_idx))
                        
                        for col_idx, cell in enumerate(row):
                            cell_elem = ET.SubElement(row_elem, "cell")
                            cell_elem.set("column", str(col_idx))
                            cell_elem.text = str(cell) if cell is not None else ""
        
        return root
    
    def prettify_xml(self, elem):
        """Return a pretty-printed XML string"""
        rough_string = ET.tostring(elem, 'unicode')
        reparsed = minidom.parseString(rough_string)
        return reparsed.toprettyxml(indent="  ")
    
    def convert_pdf_to_xml(self, pdf_path, output_path=None):
        """Main conversion method"""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        if output_path is None:
            output_path = pdf_path.with_suffix('.xml')
        
        self.logger.info(f"Converting {pdf_path} to XML...")
        
        # Try multiple extraction methods
        content = []
        
        # Primary: pdfplumber (best for mixed content)
        pdfplumber_content = self.extract_text_pdfplumber(str(pdf_path))
        if pdfplumber_content:
            content = pdfplumber_content
            self.logger.info("Successfully extracted content using pdfplumber")
        else:
            # Fallback: PyPDF2
            pypdf2_content = self.extract_text_pypdf2(str(pdf_path))
            if pypdf2_content:
                content = [{'page': item['page'], 'text': item['text'], 'tables': []} 
                          for item in pypdf2_content]
                self.logger.info("Fallback to PyPDF2 extraction")
        
        # Enhanced table extraction
        camelot_tables = self.extract_tables_camelot(str(pdf_path))
        tabula_tables = self.extract_tables_tabula(str(pdf_path))
        
        # Merge all content
        if content:
            final_content = self.merge_content(content, camelot_tables, tabula_tables)
        else:
            raise Exception("Failed to extract any content from PDF")
        
        # Create XML
        xml_root = self.create_xml(final_content, pdf_path.name)
        xml_string = self.prettify_xml(xml_root)
        
        # Save XML
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(xml_string)
        
        self.logger.info(f"XML saved to: {output_path}")
        return output_path

def main():
    os.makedirs('pdf_files',exist_ok=True)
    os.makedirs('xml_files',exist_ok=True)
    
    pdf_files = os.listdir('pdf_files')
    output_files = [os.path.splitext(f)[0] for f in pdf_files]
    
    converter = PDFToXMLConverter()
    try:
        for pdf_file,xml_file in zip(pdf_files,output_files):
            result = converter.convert_pdf_to_xml(os.path.join('pdf_files',pdf_file),os.path.join('xml_files',f"{xml_file}.xml"))
            print(f"Conversion completed: {result}")
    except Exception as e:
        print(f"Conversion failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()