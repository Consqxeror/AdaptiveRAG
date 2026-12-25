"""Native text extraction with source locators."""
from pathlib import Path

def extract(path,kind):
    if kind=='pdf':
        import pymupdf
        with pymupdf.open(path) as pdf:
            if pdf.is_encrypted or len(pdf)>300: raise ValueError('Encrypted PDF or page limit exceeded')
            for i,p in enumerate(pdf): yield f'Page {i+1}',p.get_text()
    elif kind=='docx':
        from docx import Document
        import zipfile
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist())>60*1024*1024 or len(z.infolist())>3000: raise ValueError('DOCX archive limit exceeded')
        doc=Document(path)
        for i,p in enumerate(doc.paragraphs):
            if p.text.strip(): yield f'Paragraph {i+1}',p.text
        for i,table in enumerate(doc.tables):
            for j,row in enumerate(table.rows): yield f'Table {i+1}, row {j+1}',' | '.join(c.text for c in row.cells)
    elif kind=='txt':
        text=Path(path).read_text(encoding='utf-8-sig')
        lines=text.splitlines()
        for i in range(0,len(lines),16): yield f'Lines {i+1}–{min(i+16,len(lines))}','\n'.join(lines[i:i+16])
    else: raise ValueError('Unsupported format')

