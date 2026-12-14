import json,re

def audit_export(obj):
    if isinstance(obj,list): return [audit_export(x) for x in obj]
    if not isinstance(obj,dict): raise ValueError('Expected JSON object or list')
    if 'context' in obj:
        context={x['label']:x for x in obj['context']}
        labels=set(re.findall(r'\[(S\d+)\]',obj.get('answer','')))
        cited=obj.get('citations',[])
        valid=all(context.get(x['label'])==x for x in cited) and labels=={x['label'] for x in cited}
        if obj.get('status')=='answered': valid=valid and bool(labels)
        return {'kind':'answer','citation_integrity':valid,'status':obj.get('status'),'elapsed_seconds':obj.get('elapsed_seconds'),'faithfulness':'manual review required'}
    if 'plan' in obj and 'results' in obj:
        return {'kind':'analytics','route':obj['plan'].get('route'),'result_rows':len(obj['results']),'truncated':obj.get('truncated'),'semantic_accuracy':'compare with expected rows'}
    if 'results' in obj:
        hits=obj['results']; return {'kind':'retrieval','count':len(hits),'ranking_valid':all(x['rank']==i+1 and abs(x['similarity']-(1-x['distance']))<1e-6 for i,x in enumerate(hits)) and all(a['distance']<=b['distance'] for a,b in zip(hits,hits[1:])),'relevance':'manual review required'}
    raise ValueError('Unrecognized export')

def retrieval_metrics(relevant_ranks,k):
    ranks=set(relevant_ranks); hits=[r for r in ranks if 1<=r<=k]
    return {'hit':int(bool(hits)),'precision':len(hits)/k,'reciprocal_rank':1/min(hits) if hits else 0}
