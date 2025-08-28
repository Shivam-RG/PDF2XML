# PDF to XML Converter

A robust Python tool to convert PDF files to structured XML format, with advanced support for tables and various PDF types.

## Features

- **Multiple extraction engines**: Uses PyPDF2, pdfplumber, camelot, and tabula for maximum compatibility
- **Table detection**: Advanced table extraction and preservation in XML format
- **Robust handling**: Works with various PDF types including scanned documents, forms, and complex layouts
- **Batch processing**: Convert multiple PDFs at once
- **Structured output**: Clean XML format with proper hierarchy

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Single File Conversion
```bash
python pdf_to_xml_converter.py input.pdf [output.xml]
```

### Batch Conversion
```bash
python batch_converter.py input_directory [output_directory]
```

### Programmatic Usage
```python
from pdf_to_xml_converter import PDFToXMLConverter

converter = PDFToXMLConverter()
converter.convert_pdf_to_xml("input.pdf", "output.xml")
```

## XML Structure

```xml
<document source="filename.pdf" pages="3">
  <page number="1">
    <text>Page text content...</text>
    <tables count="2">
      <table id="1" source="pdfplumber">
        <row index="0">
          <cell column="0">Header 1</cell>
          <cell column="1">Header 2</cell>
        </row>
        <row index="1">
          <cell column="0">Data 1</cell>
          <cell column="1">Data 2</cell>
        </row>
      </table>
    </tables>
  </page>
</document>
```

## Dependencies

- PyPDF2: Basic PDF text extraction
- pdfplumber: Enhanced text and table extraction
- camelot-py: Advanced table detection
- tabula-py: Alternative table extraction
- lxml: XML processing
- pandas: Data manipulation