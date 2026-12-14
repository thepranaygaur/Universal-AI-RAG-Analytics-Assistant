import math
import ollama
from modules.vector_store import MODEL, DIMENSIONS


def retrieve(collection, question, top_k=3, source_ids=None, min_similarity=None):
    question = question.strip()
    if not question or len(question) > 2000:
        raise ValueError('Enter a question of 1–2000 characters.')
    if not 1 <= top_k <= 10:
        raise ValueError('Top-K must be between 1 and 10.')
    if source_ids is not None and not source_ids:
        return []
    if min_similarity is not None and not -1 <= min_similarity <= 1:
        raise ValueError('Similarity must be between -1 and 1.')
    if not collection.count():
        return []
    where = {'source_id': {'$in': list(source_ids)}} if source_ids is not None else None
    if where is not None and not collection.get(where=where, limit=1, include=[])['ids']:
        return []
    response = ollama.embed(model=MODEL, input='search_query: '+question, truncate=False, keep_alive='0s')
    vector = response.embeddings[0]
    if len(vector) != DIMENSIONS or not all(math.isfinite(x) for x in vector) or not any(vector):
        raise ValueError('Invalid query embedding.')
    args = dict(query_embeddings=[vector], n_results=min(top_k, collection.count()), include=['documents','metadatas','distances'])
    if where is not None:
        args['where'] = where
    result = collection.query(**args)
    rows = []
    for cid, text, meta, distance in zip(result['ids'][0], result['documents'][0], result['metadatas'][0], result['distances'][0]):
        distance = float(distance)
        if not math.isfinite(distance):
            continue
        similarity = max(-1.0, min(1.0, 1-distance))
        if min_similarity is None or similarity >= min_similarity:
            rows.append({**(meta or {}), 'chunk_id': cid, 'text': text, 'distance': distance, 'similarity': similarity})
    rows.sort(key=lambda r: r['distance'])
    return [dict(row, rank=i) for i, row in enumerate(rows, 1)]
