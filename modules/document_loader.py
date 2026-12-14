import hashlib
import io
import re
import ipaddress
import socket
from urllib.parse import urlsplit
import pymupdf
from docx import Document
import requests
from bs4 import BeautifulSoup

MAX_BYTES = 10 * 1024 * 1024

def clean(text):
    return re.sub(r'\n{3,}', '\n\n', text.replace('\x00', '')).strip()

def load_document(name, data):
    if not data or len(data) > MAX_BYTES:
        raise ValueError('File must be nonempty and at most 10 MB.')
    kind = name.rsplit('.', 1)[-1].lower()
    sid = hashlib.sha256(data).hexdigest()
    parts = []
    if kind == 'pdf':
        with pymupdf.open(stream=data, filetype='pdf') as doc:
            if doc.needs_pass:
                raise ValueError('Password-protected PDF is unsupported.')
            parts = [(f'Page {i+1}', p.get_text()) for i,p in enumerate(doc)]
    elif kind == 'docx':
        doc = Document(io.BytesIO(data))
        parts = [('Document body', '\n'.join(p.text for p in doc.paragraphs))]
        for i, table in enumerate(doc.tables):
            parts.append((f'Table {i+1}', '\n'.join(' | '.join(c.text for c in row.cells) for row in table.rows)))
    elif kind == 'txt':
        for enc in ('utf-8-sig', 'cp1252', 'latin-1'):
            try:
                parts = [(f'Full text ({enc})', data.decode(enc))]
                break
            except UnicodeDecodeError:
                continue
    else:
        raise ValueError('Unsupported file type.')
    records = [dict(source_id=sid, source_name=name, source_type=kind, location=loc, text=clean(t)) for loc,t in parts if clean(t)]
    if not records:
        raise ValueError('No extractable text found. Scanned PDFs require OCR.')
    return records

def load_website(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,80,443):
        raise ValueError('Use a public HTTP(S) URL without credentials or custom ports.')
    for info in socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme=='https' else 80)):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError('Private or local addresses are not supported.')
    with requests.Session() as session:
        session.trust_env = False
        with session.get(url, timeout=(5,15), stream=True, allow_redirects=False, headers={'User-Agent':'UniversalRAGPortfolio/1.0'}) as response:
            if 300 <= response.status_code < 400:
                raise ValueError('Redirects are disabled. Enter the final public URL.')
            response.raise_for_status()
            if 'text/html' not in response.headers.get('Content-Type','').lower():
                raise ValueError('Only HTML web pages are supported.')
            data = bytearray()
            for block in response.iter_content(65536):
                data.extend(block)
                if len(data) > MAX_BYTES:
                    raise ValueError('Web page exceeds 10 MB.')
    soup = BeautifulSoup(bytes(data), 'html.parser')
    title = soup.title.get_text(strip=True) if soup.title else url
    for tag in soup(['script','style','nav','footer','header','noscript']):
        tag.decompose()
    body = soup.find('main') or soup.find('article') or soup.body or soup
    text = clean(body.get_text('\n', strip=True))
    if not text:
        raise ValueError('No extractable website text found.')
    return [dict(source_id=hashlib.sha256(url.encode()).hexdigest(), source_name=title, source_type='website', location=url, text=text)]
