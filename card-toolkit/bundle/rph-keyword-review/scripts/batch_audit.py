import struct, json, zlib, base64, sys, os, re, collections

def load_card(path):
    data=open(path,'rb').read(); pos=8; texts={}
    while pos<len(data):
        ln=struct.unpack('>I',data[pos:pos+4])[0]; typ=data[pos+4:pos+8]; chunk=data[pos+8:pos+8+ln]
        if typ==b'tEXt':
            k,_,v=chunk.partition(b'\0'); texts[k.decode('latin1')]=v.decode('latin1')
        elif typ==b'zTXt':
            k,_,v=chunk.partition(b'\0'); texts[k.decode('latin1')]=zlib.decompress(v[1:]).decode('utf-8','replace')
        pos+=12+ln
    for k in ('RoleplayHubCard','chara','ccv3'):
        if k in texts:
            raw=texts[k]
            return json.loads(raw) if raw.lstrip().startswith('{') else json.loads(base64.b64decode(raw).decode())
    raise SystemExit('no card json in '+path)

def audit(path):
    card=load_card(path); d=card.get('data',card); es=(d.get('character_book') or {}).get('entries',[])
    out={'file':os.path.basename(path),'name':d.get('name'),'notes':(d.get('creator_notes') or '')[:160],'tags':d.get('tags'),
         'entries':len(es),'const':sum(1 for e in es if e.get('constant')),
         'chars':sum(len(e.get('content') or '') for e in es),
         'const_chars':sum(len(e.get('content') or '') for e in es if e.get('constant')),
         'ui':len(d.get('uiTemplates') or []),'regex_scripts':len((d.get('extensions') or {}).get('regex_scripts') or []),
         'first_mes_len':len(d.get('first_mes') or '')}
    allk=[k for e in es for k in (e.get('keys') or [])]
    out['keys']=len(allk); out['uniq']=len(set(allk))
    out['one_char']=len([k for k in allk if len(k)==1])
    out['long20']=len([k for k in allk if len(k)>=20])
    out['regex_entries']=sum(1 for e in es if e.get('useRegex'))
    k2e=collections.defaultdict(list)
    for e in es:
        if e.get('constant'): continue
        for k in set(e.get('keys') or []): k2e[k].append(e)
    sh=[(k,v) for k,v in k2e.items() if len(v)>1]
    out['shared']=len(sh)
    out['shared_top']=[(k,len(v),sum(len(e['content']) for e in v)) for k,v in sorted(sh,key=lambda x:-len(x[1]))[:5]]
    face='\n'.join(str(d.get(k) or '') for k in ['description','personality','scenario','first_mes','mes_example','system_prompt','post_history_instructions'])+'\n'+'\n'.join(d.get('alternate_greetings') or [])
    const='\n'.join(e['content'] for e in es if e.get('constant'))
    others='\n'.join(e['content'] for e in es if not e.get('constant'))
    t=(d.get('uiTemplates') or [{}])[0]
    ivs=t.get('initialVariableState'); vs=t.get('variableSchema')
    ui=(json.dumps(ivs,ensure_ascii=False) if not isinstance(ivs,str) else str(ivs or ''))+'\n'+(vs if isinstance(vs,str) else json.dumps(vs,ensure_ascii=False))
    small=face+'\n'+const+'\n'+ui
    tiers={}
    for k in set(k for e in es if not e.get('useRegex') for k in (e.get('keys') or [])):
        tiers[k]='A' if k in small else ('C' if k in others else 'D')
    out['tiers']=dict(collections.Counter(tiers.values()))
    allD=[e for e in es if not e.get('constant') and not e.get('useRegex') and e.get('keys') and all(tiers.get(k)=='D' for k in e['keys'])]
    out['allD']=len(allD); out['allD_chars']=sum(len(e['content']) for e in allD)
    out['allD_names']=[e['comment'] for e in allD[:8]]
    sent=collections.Counter()
    for e in es:
        for s in re.split(r'(?<=[。！？\n])', e['content']):
            s=s.strip()
            if 12<=len(s)<=200: sent[s]+=1
    rep=sorted(((n,s) for s,n in sent.items() if n>1),reverse=True)
    out['rep_sent']=len(rep); out['rep_top']=[(n,s[:40]) for n,s in rep[:3]]
    text=others
    expl=sum(text.count(w) for w in ['肉棒','小穴','阴蒂','龟头','精液','高潮','乳头','射精','爱液','做爱','阴茎','阴道','性交'])
    out['explicit']=expl
    return out

for p in sys.argv[1:]:
    try:
        print(json.dumps(audit(p),ensure_ascii=False,indent=1))
    except Exception as ex:
        print(json.dumps({'file':os.path.basename(p),'ERROR':str(ex)},ensure_ascii=False))
    print('-'*80)
