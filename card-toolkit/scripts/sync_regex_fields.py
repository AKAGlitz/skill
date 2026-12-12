#!/usr/bin/env python3
"""Explicit field synchronization, outputs a new JSON, never overwrites input.
python3 scripts/sync_regex_fields.py card.json -o card-synced.json --source replacement
"""
import argparse,json,pathlib,os
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('card');p.add_argument('-o','--output',required=True)
p.add_argument('--source',choices=['replacement','replaceString'],required=True)
a=p.parse_args();src=pathlib.Path(a.card).resolve();dst=pathlib.Path(a.output).resolve()
if src==dst or dst.exists():p.error('output must be new and different from input')
d=json.loads(src.read_text(encoding='utf8'));data=d.get('data',d)
scripts=data.get('extensions',{}).get('regex_scripts',data.get('regex_scripts',[]));n=0
for s in scripts:
 if a.source not in s:raise SystemExit('selected source field missing; no output written')
 v=s[a.source]
 if not isinstance(v,str):raise SystemExit('replacement must be string')
 s['replacement']=s['replaceString']=v;n+=1
dst.parent.mkdir(parents=True,exist_ok=True)
with dst.open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
print('synchronized scripts:',n,'output:',dst)
