"""Compile a bounded, declarative rate-limit analysis plan into SQLite SQL."""
import math
import pandas as pd

MODES=['violations','total_excess','violation_rate','allowed_total','compliant','distinct_violators','excess_by_group']

def compile_plan(df,p):
    def col(name,numeric=False):
        if name not in df.columns: raise ValueError('Unknown plan column: '+str(name))
        if numeric and not pd.api.types.is_numeric_dtype(df[name]): raise ValueError('Expected numeric column: '+name)
        return '"'+name.replace('"','""')+'"'
    def literal(v): return "'"+v.replace("'","''")+"'"
    mode=p['mode']
    if mode not in MODES: raise ValueError('Unsupported policy operation')
    rate=float(p['rate'])
    if not math.isfinite(rate) or rate<0: raise ValueError('Invalid policy rate')
    actual=col(p['actual'],True); qty=col(p['quantity'],True)
    if not p['scope']: raise ValueError('Explicit policy scope required')
    filters=[]
    for f in p['scope']:
        c=col(f['column']); v=f['value']
        if v not in df[f['column']].dropna().astype(str).unique(): raise ValueError('Unknown scope value')
        filters.append(f'CAST({c} AS TEXT) = {literal(v)}')
    allowed=f'({qty} * {rate})'; excess=f'({actual} - {allowed})'
    base=' FROM data WHERE '+' AND '.join(filters+[f'{qty} > 0',f'{actual} IS NOT NULL'])
    positive=f' AND {excess} > 0'
    if mode=='violations': return f'SELECT {col(p["entity"])}, {excess} AS ExcessAmount'+base+positive+' ORDER BY ExcessAmount DESC'
    if mode=='compliant': return f'SELECT {col(p["entity"])}'+base+f' AND {excess} <= 0'
    if mode=='total_excess': return f'SELECT COALESCE(SUM({excess}),0) AS TotalExcess'+base+positive
    if mode=='allowed_total': return f'SELECT SUM({allowed}) AS AllowedTotal'+base
    if mode=='distinct_violators': return f'SELECT COUNT(DISTINCT {col(p["entity"])}) AS Violators'+base+positive
    if mode=='violation_rate': return f'SELECT 100.0 * SUM(CASE WHEN {excess} > 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0) AS ViolationPercentage'+base
    group=col(p['entity'])
    return f'SELECT {group}, SUM({excess}) AS TotalExcess'+base+positive+f' GROUP BY {group} ORDER BY TotalExcess DESC LIMIT 1'
