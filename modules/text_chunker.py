import hashlib
import json
import re


def chunk_records(records, chunk_size=800, overlap=120):
    if not isinstance(chunk_size, int) or not isinstance(overlap, int) or chunk_size < 1 or not 0 <= overlap < chunk_size:
        raise ValueError('Require chunk_size > overlap >= 0.')
    chunks = []
    for section_index, record in enumerate(records):
        text = record['text']
        start = 0
        number = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                minimum = start + max(overlap + 1, chunk_size // 2)
                for pattern in (r'\n\n', r'\n', r'[.!?]\s+', r'\s+'):
                    boundaries = [m.end() + start for m in re.finditer(pattern, text[start:end]) if m.end() + start >= minimum]
                    if boundaries:
                        end = boundaries[-1]
                        break
            piece = text[start:end]
            if piece.strip():
                number += 1
                identity = [record['source_id'], record['location'], section_index, start, end, piece]
                chunks.append({**record, 'text': piece, 'chunk_id': hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest(), 'chunk_number': number, 'section_index': section_index, 'start_char': start, 'end_char': end, 'characters': len(piece)})
            if end == len(text):
                break
            start = end - overlap
    return chunks
