from pathlib import Path
import math
import chromadb
import ollama

MODEL = 'nomic-embed-text'
DIMENSIONS = 768
BATCH_SIZE = 16
COLLECTION = 'universal_knowledge'


def open_collection(path):
    Path(path).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(path))
    collection = client.get_or_create_collection(
        name=COLLECTION, metadata={'hnsw:space': 'cosine', 'embedding_model': MODEL},
        embedding_function=None)
    if (collection.metadata or {}).get('embedding_model') != MODEL or (collection.metadata or {}).get('hnsw:space') != 'cosine':
        raise ValueError('Collection configuration mismatch. Use a new vector database directory.')
    return collection


def index_chunks(collection, chunks, progress=None):
    # Additive indexing: never silently delete persistent documents.
    unique = {c['chunk_id']: c for c in chunks}
    pending = []
    for offset in range(0, len(unique), 256):
        ids = list(unique)[offset:offset+256]
        existing = set(collection.get(ids=ids, include=[])['ids'])
        pending.extend(unique[i] for i in ids if i not in existing)
    written = 0
    try:
        for offset in range(0, len(pending), BATCH_SIZE):
            batch = pending[offset:offset+BATCH_SIZE]
            response = ollama.embed(model=MODEL, input=['search_document: '+c['text'] for c in batch], truncate=False, keep_alive='0s')
            vectors = response.embeddings
            if len(vectors) != len(batch) or any(len(v)!=DIMENSIONS or not all(math.isfinite(x) for x in v) for v in vectors):
                raise ValueError('Unexpected embedding shape or invalid values.')
            collection.upsert(ids=[c['chunk_id'] for c in batch], embeddings=vectors,
                documents=[c['text'] for c in batch],
                metadatas=[{k:v for k,v in c.items() if k not in ('text','chunk_id') and isinstance(v,(str,int,float,bool))} for c in batch])
            written += len(batch)
            if progress:
                progress(written / len(pending))
    except Exception as exc:
        raise RuntimeError(f'Indexing stopped after {written} new chunks. Completed batches remain saved; retry to resume. {exc}') from exc
    return written, len(unique)-len(pending)


def inventory(collection):
    result = []
    for offset in range(0, collection.count(), 500):
        page = collection.get(limit=500, offset=offset, include=['metadatas'])
        result.extend({'chunk_id': i, **(m or {})} for i,m in zip(page['ids'],page['metadatas']))
    return result
