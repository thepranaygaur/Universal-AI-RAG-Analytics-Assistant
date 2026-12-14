import streamlit as st
import pandas as pd
from modules.document_loader import load_document, load_website
from modules.text_chunker import chunk_records

st.set_page_config(page_title='Universal AI RAG Assistant', page_icon='🧠', layout='wide')
st.title('🧠 Universal AI RAG & Analytics Assistant')
st.caption('Phase 9.1 — Reliability and navigation')
page=st.sidebar.radio('Navigation',['Knowledge Base','Semantic Search','Question Answering','AI Chat','Analytics & Hybrid','Evaluation'])
from pathlib import Path
import json, time, hashlib
from modules.vector_store import open_collection, index_chunks, inventory, MODEL, DIMENSIONS
from modules.retrieval import retrieve
from modules.rag_pipeline import generate_answer
if 'sources' not in st.session_state:
    st.session_state.sources = {}
sources = st.session_state.sources

def store(records):
    sources[records[0]['source_id']] = records

if page == 'Knowledge Base':
    with st.sidebar:
        st.header('Knowledge sources')
        files = st.file_uploader('Upload documents', type=['pdf','docx','txt'], accept_multiple_files=True)
        if st.button('Extract documents'):
            for file in files or []:
                try:
                    store(load_document(file.name, file.getvalue()))
                    st.success(f'Loaded: {file.name}')
                except Exception as error:
                    st.error(f'{file.name}: {error}')
        url = st.text_input('Public website URL')
        if st.button('Extract website'):
            try:
                store(load_website(url.strip()))
                st.success('Website loaded')
            except Exception as error:
                st.error(str(error))
        if st.button('Clear all sources'):
            sources.clear()

    records = [r for group in sources.values() for r in group]
    a,b,c = st.columns(3)
    a.metric('Session uploaded sources', len(sources))
    b.metric('Extracted Sections', len(records))
    c.metric('Characters', sum(len(r['text']) for r in records))
    st.divider()
    if not records:
        st.info('Upload a document or enter a public website URL to begin.')
    else:
        st.dataframe(pd.DataFrame([{k:v for k,v in r.items() if k not in ('text','source_id')} | {'characters':len(r['text'])} for r in records]), hide_index=True)
        selected = st.selectbox('Select source', list(sources), format_func=lambda key: sources[key][0]['source_name'])
        group = sources[selected]
        index = st.selectbox('Select section', range(len(group)), format_func=lambda i: group[i]['location'])
        st.subheader('Extracted text preview')
        st.text_area('Text', group[index]['text'][:20000], height=350, disabled=True, key=f'{selected}-{index}')
        st.download_button('Download extracted source text', '\n\n'.join(r['text'] for r in group), file_name='extracted_text.txt')
        if st.button('Remove selected source'):
            del sources[selected]
            st.rerun()
    st.caption('Uploaded sources are session-only. Indexed chunks persist separately; removing uploads does not delete indexed data.')


    st.divider()
    st.header("Text Chunking & Metadata")
    size = st.slider("Chunk size (characters)", 200, 1600, 800, 100)
    overlap = st.slider("Overlap (characters)", 0, min(300, size - 1), min(120, size - 1), 1)
    # Recompute from current sources so removed documents cannot leave stale chunks.
    chunks = chunk_records(records, size, overlap)
    a, b, c = st.columns(3)
    a.metric("Total chunks", len(chunks))
    b.metric("Average chunk length", round(sum(x['characters'] for x in chunks) / len(chunks)) if chunks else 0)
    c.metric("Maximum chunk length", max((x['characters'] for x in chunks), default=0))
    if chunks:
        st.dataframe(pd.DataFrame([{k:v for k,v in x.items() if k != 'text'} for x in chunks]), hide_index=True)
        choice = st.selectbox("Preview chunk", range(len(chunks)), format_func=lambda i: f"{chunks[i]['source_name']} | {chunks[i]['location']} | Chunk {chunks[i]['chunk_number']}")
        chunk = chunks[choice]
        st.code(chunk['text'], language=None)
        st.json({k:v for k,v in chunk.items() if k != 'text'})
        st.download_button("Download chunks JSON", pd.DataFrame(chunks).to_json(orient='records', force_ascii=False, indent=2), file_name='chunks.json', mime='application/json')
    else:
        st.info("Load sources to generate chunks automatically.")

    st.divider()
    st.header('Embeddings & Vector Database')
    from pathlib import Path
    from modules.vector_store import open_collection, index_chunks, inventory, MODEL, DIMENSIONS

    st.caption(f'Model: {MODEL} | Expected dimensions: {DIMENSIONS} | Cosine distance')
    st.info('Indexing adds new chunk IDs and skips existing IDs. Changing chunk settings can create additional versions. Delete the indexed source before rebuilding it. Uploaded source removal does not delete persistent vectors.')
    try:
        collection = open_collection(Path(__file__).resolve().parent / 'vector_db')
        if st.button('Index current chunks', disabled=not chunks, type='primary'):
            bar = st.progress(0.0)
            try:
                with st.spinner('Generating embeddings and saving vectors...'):
                    added, skipped = index_chunks(collection, chunks, bar.progress)
                bar.progress(1.0)
                st.success(f'Indexed {added} new chunks; skipped {skipped} existing chunks.')
            except Exception as error:
                st.error(str(error))
        rows = inventory(collection)
        grouped = {}
        for row in rows:
            grouped.setdefault(row['source_id'], []).append(row)
        a,b,c = st.columns(3)
        a.metric('Indexed chunks', collection.count())
        b.metric('Indexed sources', len(grouped))
        c.metric('Expected dimensions', DIMENSIONS)
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True)
            selected_id = st.selectbox('Indexed source to inspect or delete', list(grouped), format_func=lambda i: grouped[i][0]['source_name']+' | '+i[:8])
            selected_chunk = st.selectbox('Stored chunk', [r['chunk_id'] for r in grouped[selected_id]])
            stored = collection.get(ids=[selected_chunk], include=['documents','metadatas','embeddings'])
            st.code(stored['documents'][0], language=None)
            vector = stored['embeddings'][0]
            st.write('Actual embedding dimensions:', len(vector))
            st.json([float(x) for x in vector[:10]])
            if st.checkbox('Confirm deletion of selected indexed source') and st.button('Delete indexed source'):
                collection.delete(where={'source_id': selected_id})
                st.rerun()
            if st.checkbox('Confirm deletion of ALL indexed chunks') and st.button('Clear vector database'):
                # Delete in bounded batches, preserving collection configuration.
                while collection.count():
                    ids = collection.get(limit=256, include=[])['ids']
                    collection.delete(ids=ids)
                st.rerun()
        else:
            st.info('No indexed chunks yet. Upload documents and index current chunks.')
    except Exception as error:
        st.error(f'Vector database error: {error}')

if page == 'Semantic Search':
    st.divider()
    st.header('Semantic Search & Retrieval')
    from modules.retrieval import retrieve
    import json
    import time
    import hashlib

    try:
        search_collection = open_collection(Path(__file__).resolve().parent / 'vector_db')
        search_rows = inventory(search_collection)
        names = {r['source_id']: r['source_name'] for r in search_rows}
        if not names:
            st.info('Index documents before searching.')
            st.session_state.pop('retrieval_result', None)
        else:
            question = st.text_input('Search question', max_chars=2000)
            scope = st.radio('Search scope', ['All indexed sources', 'Selected sources'], horizontal=True)
            selected_sources = None if scope == 'All indexed sources' else st.multiselect('Filter indexed sources', list(names), format_func=lambda i: names[i]+' | '+i[:8])
            top_k = st.slider('Top-K results', 1, 10, 3)
            use_threshold = st.checkbox('Enable minimum similarity threshold')
            threshold = st.slider('Minimum cosine similarity', -1.0, 1.0, 0.3, 0.05) if use_threshold else None
            fingerprint = hashlib.sha256(json.dumps([question, selected_sources, top_k, threshold, sorted(r['chunk_id'] for r in search_rows)], ensure_ascii=False).encode()).hexdigest()
            if st.button('Search knowledge base', type='primary', disabled=not question.strip() or selected_sources == []):
                st.session_state.pop('retrieval_result', None)
                try:
                    start = time.perf_counter()
                    with st.spinner('Embedding query and retrieving chunks...'):
                        hits = retrieve(search_collection, question, top_k, selected_sources, threshold)
                    st.session_state.retrieval_result = (fingerprint, hits, time.perf_counter()-start)
                except Exception as error:
                    st.error(f'Search failed: {error}')
            saved = st.session_state.get('retrieval_result')
            if saved and saved[0] == fingerprint:
                _, hits, elapsed = saved
                a,b,c = st.columns(3)
                a.metric('Retrieved chunks', len(hits))
                b.metric('Best similarity', f"{hits[0]['similarity']:.3f}" if hits else 'N/A')
                c.metric('Search time', f'{elapsed:.2f} s')
                if not hits:
                    st.warning('No chunks matched the selected scope and threshold.')
                else:
                    st.caption('Similarity measures vector alignment, not factual confidence.')
                    st.dataframe(pd.DataFrame([{k:r.get(k) for k in ['rank','source_name','location','similarity','distance']} for r in hits]), hide_index=True)
                    for r in hits:
                        with st.expander(f"#{r['rank']} | {r.get('source_name')} | {r.get('location')} | Similarity {r['similarity']:.3f}", expanded=r['rank']==1):
                            st.text(r['text'])
                            st.json({k:v for k,v in r.items() if k!='text'})
                    st.download_button('Download retrieval results JSON', json.dumps({'question':question,'top_k':top_k,'source_ids':selected_sources,'min_similarity':threshold,'results':hits}, ensure_ascii=False, indent=2), file_name='retrieval_results.json', mime='application/json')
            elif saved:
                st.session_state.pop('retrieval_result', None)
    except Exception as error:
        st.error(f'Retrieval unavailable: {error}')

if page == 'Question Answering':
    st.divider()
    st.header('AI Question Answering & Source Citations')
    from modules.rag_pipeline import generate_answer
    try:
        rag_collection = open_collection(Path(__file__).resolve().parent / 'vector_db')
        rag_rows = inventory(rag_collection)
        rag_names = {r['source_id']:r['source_name'] for r in rag_rows}
        if not rag_names:
            st.info('Index documents before asking questions.')
            st.session_state.pop('rag_result',None)
        else:
            rq = st.text_input('Ask your knowledge base',max_chars=1000)
            rs = st.multiselect('Restrict answer to sources (empty = all)',list(rag_names),format_func=lambda i:rag_names[i]+' | '+i[:8])
            rk = st.slider('Answer retrieval Top-K',1,5,3)
            rf = hashlib.sha256(json.dumps([rq,rs,rk,sorted(r['chunk_id'] for r in rag_rows)]).encode()).hexdigest()
            if st.button('Generate grounded answer',type='primary',disabled=not rq.strip()):
                st.session_state.pop('rag_result',None)
                try:
                    start = time.perf_counter()
                    with st.spinner('Retrieving evidence and generating answer...'):
                        rh = retrieve(rag_collection,rq,rk,rs or None)
                        result = generate_answer(rq,rh)
                    result.update(elapsed_seconds=round(time.perf_counter()-start,3),top_k=rk,source_ids=rs or None)
                    st.session_state.rag_result=(rf,result)
                except Exception as error:
                    st.error(f'Answer generation failed: {error}')
            saved_rag=st.session_state.get('rag_result')
            if saved_rag and saved_rag[0]==rf:
                result=saved_rag[1]
                st.write('Status:',result['status'])
                st.text(result['answer'])
                st.caption(f"Elapsed: {result['elapsed_seconds']} s | Context chunks: {len(result['context'])}")
                for s in result['citations']:
                    with st.expander(f"[{s['label']}] {s['source_name']} | {s['location']}"):
                        st.text(s['text'])
                        st.caption(s['chunk_id'])
                with st.expander('All evidence supplied to model'):
                    st.json(result['context'])
                st.download_button('Download RAG answer JSON',json.dumps(result,ensure_ascii=False,indent=2),file_name='rag_answer.json',mime='application/json')
            elif saved_rag:
                st.session_state.pop('rag_result',None)
    except Exception as error:
        st.error(f'RAG unavailable: {error}')

if page == 'AI Chat':
    st.divider()
    st.header('Conversational Knowledge Assistant')
    from modules.conversation import answer_turn
    try:
        cc = open_collection(Path(__file__).resolve().parent / 'vector_db')
        cr = inventory(cc)
        cn = {r['source_id']:r['source_name'] for r in cr}
        st.caption('Recent three turns resolve references. Each answer uses freshly retrieved evidence. Chat history is session-only.')
        cs = st.multiselect('Chat source scope (empty = all)',list(cn),format_func=lambda i:cn[i]+' | '+i[:8],key='chat_scope')
        ck = st.slider('Chat retrieval Top-K',1,5,3,key='chat_k')
        cf = hashlib.sha256(json.dumps([sorted(cs),ck,sorted(r['chunk_id'] for r in cr)]).encode()).hexdigest()
        if st.session_state.get('chat_fingerprint') != cf:
            if st.session_state.get('chat_turns'):
                st.info('Knowledge base or chat settings changed; conversation reset.')
            st.session_state.chat_turns=[]
            st.session_state.chat_fingerprint=cf
        if st.button('Clear conversation',key='clear_chat'):
            st.session_state.chat_turns=[]
            st.rerun()
        turns=st.session_state.chat_turns
        if not cn:
            st.info('Index documents before starting a conversation.')
        else:
            for i,t in enumerate(turns):
                with st.chat_message('user'):
                    st.text(t['original_question'])
                with st.chat_message('assistant'):
                    st.text(t['answer'])
                    st.caption(f"Status: {t['status']} | {t['elapsed_seconds']} s")
                    with st.expander('Search query and evidence'):
                        st.text(t['rewritten_question'])
                        st.json(t['context'])
                    for s in t['citations']:
                        with st.expander(f"[{s['label']}] {s['source_name']} | {s['location']}"):
                            st.text(s['text'])
            if turns:
                st.download_button('Download conversation JSON',json.dumps(turns,ensure_ascii=False,indent=2),file_name='conversation.json',mime='application/json')
            with st.container():
                cq=st.chat_input('Ask a question or follow-up',max_chars=1000,key='chat_question')
            if cq:
                try:
                    start=time.perf_counter()
                    with st.spinner('Resolving question and retrieving fresh evidence...'):
                        turn=answer_turn(cc,cq,turns,ck,cs or None)
                    turn['elapsed_seconds']=round(time.perf_counter()-start,3)
                    turns.append(turn)
                    st.session_state.chat_turns=turns[-30:]
                    st.rerun()
                except Exception as error:
                    st.error(f'Chat failed: {error}')
    except Exception as error:
        st.error(f'Conversation unavailable: {error}')

if page == 'Analytics & Hybrid':
    st.divider()
    st.header('Structured Analytics & Hybrid RAG')
    from modules.analytics import load_tables, schema, route, generate_reviewed_plan, execute, validate_sql
    st.caption('Single selected CSV or Excel sheet per query. Review generated SQL before execution.')
    up=st.file_uploader('Upload analytics dataset',type=['csv','xlsx'],key='analytics_upload')
    if up:
        try:
            tables=load_tables(up.name,up.getvalue())
            sheet=st.selectbox('Analytics table',list(tables))
            df=tables[sheet]
            st.caption(f'Active dataset: {up.name} | Sheet: {sheet}')
            a,b,c=st.columns(3)
            a.metric('Rows',len(df)); b.metric('Columns',len(df.columns)); c.metric('Missing cells',int(df.isna().sum().sum()))
            st.dataframe(df.head(20))
            st.dataframe(pd.DataFrame(schema(df)))
            aq=st.text_input('Business question',max_chars=1000,key='analytics_question')
            mode=st.selectbox('Query route',['Auto','Document','Analytics','Hybrid'])
            pq=st.text_input('Policy question (required for Hybrid)',max_chars=1000,help='Specify the document fact needed for the calculation.')
            ac=open_collection(Path(__file__).resolve().parent/'vector_db')
            ar=inventory(ac)
            fingerprint=hashlib.sha256(up.getvalue()+json.dumps([up.name,sheet,aq,mode,pq,sorted(r['chunk_id'] for r in ar)]).encode()).hexdigest()
            if st.session_state.get('analytics_fp')!=fingerprint:
                st.session_state.analytics_fp=fingerprint
                st.session_state.pop('analytics_plan',None)
                st.session_state.pop('analytics_output',None)
            if st.button('Prepare analysis',disabled=not aq.strip()):
                st.session_state.pop('analytics_plan',None); st.session_state.pop('analytics_output',None)
                with st.spinner('Preparing analysis...'):
                    chosen=route(aq,df,pq) if mode=='Auto' else mode.lower()
                    policy=None; sql=None; checks=None
                    if chosen in ('document','hybrid'):
                        if chosen=='hybrid' and not pq.strip(): raise ValueError('Auto or manual route requires a document rule. Enter a policy question, or select Analytics if the dataset alone is sufficient.')
                        question=pq if chosen=='hybrid' else aq
                        policy_key=hashlib.sha256(json.dumps([question,sorted(r['chunk_id'] for r in ar)],ensure_ascii=False).encode()).hexdigest()
                        cache=st.session_state.setdefault('policy_cache',{})
                        if chosen=='hybrid' and policy_key in cache:
                            policy=cache[policy_key]
                        else:
                            policy=generate_answer(question,retrieve(ac,question,3))
                            if chosen=='hybrid' and policy['status']=='answered':
                                if len(cache)>=16: cache.clear()
                                cache[policy_key]=policy
                    if chosen=='analytics':
                        sql,checks=generate_reviewed_plan(aq,df,{'answer':policy['answer'],'citations':policy['citations']} if policy else None)
                    st.session_state.analytics_plan={'route':chosen,'policy':policy,'sql':sql,'checks':checks}
                    if chosen=='hybrid' and policy['status']=='answered':
                        from modules.policy_auto import suggest
                        mapping_key=hashlib.sha256(up.getvalue()+json.dumps([up.name,sheet,policy_key,policy['answer'],policy['citations']],sort_keys=True).encode()).hexdigest()
                        mappings=st.session_state.setdefault('verified_mappings',{})
                        current=st.session_state.analytics_plan
                        current['mapping_key']=mapping_key
                        current['form_revision']=str(time.time_ns())
                        try:
                            current['suggestion'],current['suggestion_note']=suggest(aq,df,policy,mappings.get(mapping_key))
                        except Exception as exc:
                            current['suggestion_note']='Automatic mapping unavailable; use manual form: '+str(exc)
            plan=st.session_state.get('analytics_plan')
            if plan:
                st.write('Selected route:',plan['route'])
                if plan['policy']:
                    st.text(plan['policy']['answer'])
                    for s in plan['policy']['citations']:
                        with st.expander(f"[{s['label']}] {s['source_name']} | {s['location']}"):
                            st.text(s['text'])
                if plan['route']=='hybrid' and plan['policy'] and plan['policy']['status']!='answered':
                    st.warning('The requested policy could not be established from indexed evidence. No policy SQL was generated.')
                if plan['route']=='hybrid' and plan['policy']['status']=='answered':
                    from modules.policy_sql import compile_plan, MODES
                    st.subheader('Verify policy parameters')
                    st.caption(plan.get('suggestion_note','Verify parameters against cited evidence.'))
                    defaults=plan.get('suggestion',{})
                    def idx(options,key):
                        return options.index(defaults[key]) if defaults.get(key) in options else 0
                    scope_defaults={x['column']:x['value'] for x in defaults.get('scope',[])}
                    numeric_cols=list(df.select_dtypes(include='number').columns)
                    if not numeric_cols:
                        st.warning('Numeric columns required for rate-based analysis.')
                    else:
                        with st.form('policy_verify_'+fingerprint+'_'+plan.get('form_revision','')):
                            operation=st.selectbox('Operation',MODES,index=idx(MODES,'mode'))
                            actual=st.selectbox('Actual amount column',numeric_cols,index=idx(numeric_cols,'actual'))
                            quantity=st.selectbox('Quantity column',numeric_cols,index=idx(numeric_cols,'quantity'))
                            rate=st.number_input('Verified rate per unit',min_value=0.0,value=float(defaults.get('rate',0)))
                            entity=st.selectbox('Entity or grouping column',list(df.columns),index=idx(list(df.columns),'entity'))
                            scope_cols=st.multiselect('Mandatory scope columns',list(df.columns),default=list(scope_defaults))
                            # Enter exact dataset values; compiler checks membership.
                            scope_text=st.text_area('Scope values as JSON object (e.g. {"TravelType":"Domestic"})',value=json.dumps(scope_defaults))
                            approved=st.checkbox('I verified the rate, units, scope and operation against the cited source and business question.')
                            submit=st.form_submit_button('Compile verified policy SQL')
                        if submit:
                            plan['sql']=None
                            st.session_state.pop('analytics_output',None)
                            if not approved: raise ValueError('Confirm policy parameters before compiling.')
                            scope_obj=json.loads(scope_text)
                            if not isinstance(scope_obj,dict) or set(scope_obj)!=set(scope_cols) or not all(isinstance(v,str) for v in scope_obj.values()):
                                raise ValueError('Scope JSON must contain exactly the selected scope columns with string values.')
                            if actual==quantity: raise ValueError('Choose distinct amount and quantity columns.')
                            if rate<=0: raise ValueError('Enter a positive verified rate.')
                            params={'mode':operation,'actual':actual,'quantity':quantity,'rate':rate,'entity':entity,'scope':[{'column':k,'value':v} for k,v in scope_obj.items()]}
                            sql=compile_plan(df,params)
                            validate_sql(df,sql)
                            plan['sql']=sql
                            mappings=st.session_state.setdefault('verified_mappings',{})
                            if len(mappings)>=32: mappings.clear()
                            if plan.get('mapping_key'):
                                mappings[plan['mapping_key']]=params
                            plan['checks']={'compiler':'Human-verified deterministic rate-limit SQL','plan':params,'human_verified':True,'review':{'verdict':'human_verified_parameters','issues':[]}}
                if plan['sql']:
                    with st.expander('Query plan and AI semantic review',expanded=True):
                        st.json(plan['checks'])
                        st.caption('Verify SQL against source evidence and the confirmed parameters.')
                    reviewed_sql=st.text_area('Review or edit SQL (table name: data)',value=plan['sql'],key='review_sql_'+fingerprint+'_'+hashlib.sha256(plan['sql'].encode()).hexdigest())
                    if st.session_state.get('executed_sql') != reviewed_sql:
                        st.session_state.pop('analytics_output',None)
                    st.warning('Review SQL, column meanings and any policy thresholds before execution. Read-only does not guarantee semantic correctness.')
                    if plan['checks'].get('requires_manual_review'):
                        st.warning('Automatic semantic review did not pass after correction attempts. Inspect and correct SQL before execution.')
                    if st.button('Execute reviewed SQL'):
                        st.session_state.pop('analytics_output',None)
                        validate_sql(df,reviewed_sql)
                        result,truncated=execute(df,reviewed_sql)
                        st.session_state.executed_sql=reviewed_sql
                        st.session_state.analytics_output=(result,truncated)
                    if 'analytics_output' in st.session_state:
                        result,truncated=st.session_state.analytics_output
                        st.dataframe(result)
                        if truncated: st.warning('Showing first 1,000 result rows; output is truncated.')
                        st.caption(f'Dataset: {up.name} | Sheet: {sheet} | Input rows: {len(df)}')
                        numeric=list(result.select_dtypes(include='number').columns)
                        if numeric and len(result.columns)>1 and not result.empty:
                            x=st.selectbox('Chart category',list(result.columns),key='analytics_x')
                            y=st.selectbox('Chart value',numeric,key='analytics_y')
                            if x!=y: st.bar_chart(result,x=x,y=y)
                        st.download_button('Download analytics CSV',result.to_csv(index=False),file_name='analytics_results.csv')
                        report={'question':aq,'dataset':up.name,'sheet':sheet,'input_rows':len(df),'plan':{**plan,'sql':reviewed_sql,'generated_sql':plan['sql']},'truncated':truncated,'results':json.loads(result.to_json(orient='records'))}
                        st.download_button('Download analytics audit JSON',json.dumps(report,ensure_ascii=False,indent=2),file_name='analytics_audit.json')
        except Exception as error:
            st.error(f'Analytics unavailable: {error}')
    else:
        st.session_state.pop('analytics_fp',None)
        st.session_state.pop('analytics_plan',None)
        st.session_state.pop('analytics_output',None)
        st.info('Upload a CSV or Excel workbook to begin. Existing document chat remains available above.')

if page == 'Evaluation':
    st.divider()
    st.header('Evaluation & Security')
    from modules.evaluation import audit_export, retrieval_metrics
    st.caption('Structural checks are automated. Relevance and factual support require human judgment.')
    ev=st.file_uploader('Upload previous audit JSON',type=['json'],key='eval_upload')
    if ev:
        try:
            if ev.size>10*1024*1024: raise ValueError('Maximum 10 MB')
            audit=audit_export(json.loads(ev.getvalue()))
            st.json(audit)
            st.download_button('Download evaluation audit',json.dumps(audit,indent=2),file_name='evaluation_audit.json')
        except Exception as error: st.error(str(error))
    ek=st.number_input('Evaluation Top-K',1,10,3)
    er=st.multiselect('Manually verified relevant ranks',list(range(1,int(ek)+1)))
    st.json(retrieval_metrics(er,int(ek)))

