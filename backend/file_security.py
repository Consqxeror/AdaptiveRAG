"""Upload validation before parsing. Does not claim malware scanning."""
from pathlib import Path
import zipfile
import codecs

class InvalidUpload(ValueError):
    pass

def validate_file(path: Path, kind: str):
    with path.open('rb') as f:
        head=f.read(8)
    if not head:
        raise InvalidUpload('Empty file')
    if kind=='pdf':
        if not head.startswith(b'%PDF-'): raise InvalidUpload('Invalid PDF signature')
    elif kind=='docx':
        if not head.startswith(b'PK\x03\x04'): raise InvalidUpload('Invalid DOCX signature')
        try:
            with zipfile.ZipFile(path) as z:
                entries=z.infolist(); names=set(z.namelist())
                if len(entries)>3000 or sum(i.file_size for i in entries)>60*1024*1024:
                    raise InvalidUpload('DOCX expansion limit exceeded')
                if len(names)!=len(entries) or not {'[Content_Types].xml','word/document.xml'}<=names:
                    raise InvalidUpload('Invalid DOCX package')
                for i in entries:
                    normalized=i.filename.replace('\\','/')
                    if normalized.startswith('/') or '..' in normalized.split('/') or i.flag_bits&1 or normalized.lower().endswith('vbaproject.bin'):
                        raise InvalidUpload('Unsafe DOCX entry')
        except (zipfile.BadZipFile,RuntimeError) as e:
            raise InvalidUpload('Malformed DOCX package') from e
    elif kind=='txt':
        decoder=codecs.getincrementaldecoder('utf-8-sig')('strict')
        try:
            with path.open('rb') as f:
                for block in iter(lambda:f.read(65536),b''):
                    if b'\x00' in block: raise InvalidUpload('Binary data is not supported in TXT')
                    decoder.decode(block)
                decoder.decode(b'',final=True)
        except UnicodeError as e: raise InvalidUpload('TXT must use UTF-8 encoding') from e
    else: raise InvalidUpload('Unsupported file type')
