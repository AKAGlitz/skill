#!/usr/bin/env python3
"""Validate or export this package; paths explicit, no sync/delete of external skills."""
import argparse,pathlib,zipfile,re,sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',default=str(pathlib.Path(__file__).resolve().parent.parent));p.add_argument('--out');p.add_argument('--check',action='store_true')
a=p.parse_args();r=pathlib.Path(a.root).resolve()
required=['SKILL.md','WORKFLOW.md','INDEX.md','README.md','docs/01-世界书与大世界/01-分层导引与条目颗粒度.md','docs/01-世界书与大世界/06-主题驱动与系统观.md','docs/02-人设剧情与场景/01-正统面具与长线人设.md','docs/03-关键词与审核/01-关键词三通路与可达性审查.md','docs/05-验收与排障/01-AI验收门径与联动自查.md','scripts/sta1n_jobs.py','scripts/plan_card.py','scripts/content_metrics.py','scripts/build_ui_kit.py','scripts/gate_all.py','scripts/audit/reachability_audit.py','templates/entry_recipes.json','templates/production_intake.example.json','templates/mechanism_map.example.md','templates/alignment_table.example.md','templates/ui_kit/ui_config.example.json','components/dynamic_worldbook/panel_template.html']
for name in required:
 if not (r/name).is_file():raise SystemExit('missing '+name)
files=[]
for f in r.rglob('*'):
 if not f.is_file():continue
 if '__pycache__' in f.parts or f.suffix=='.pyc':continue
 if f.name in ['config.yaml','key.txt','.credentials.yaml']:raise SystemExit('private config in package')
 if f.suffix in ['.tmp','.bak','.backup']:raise SystemExit('temporary file in package')
 try:s=f.read_text(encoding='utf8')
 except UnicodeError:s=''
 if re.search(r'\bsk-[A-Za-z0-9]{24,}\b',s):raise SystemExit('possible credential in '+str(f.relative_to(r)))
 files.append(f)
# Top-level entry docs must have zero broken links.
route_docs=[r/'SKILL.md',r/'WORKFLOW.md',r/'INDEX.md',r/'README.md']
for doc in route_docs:
 for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',doc.read_text(encoding='utf8')):
  target=target.strip('<>').split('#',1)[0]
  if not target or '://' in target:continue
  resolved=(doc.parent/target).resolve()
  if not resolved.is_relative_to(r) or not resolved.exists():raise SystemExit('broken route '+str(doc.relative_to(r))+' -> '+target)
print('PACKAGE_CHECK_OK',len(files),'files (not runtime or semantic proof)')
if a.out:
 dst=pathlib.Path(a.out).resolve()
 if dst.exists():raise SystemExit('output exists; choose a new version')
 if dst.is_relative_to(r):raise SystemExit('output must be outside source package')
 dst.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(f,pathlib.Path(r.name)/f.relative_to(r))
 with zipfile.ZipFile(dst) as z:
  if z.testzip():raise SystemExit('zip CRC failed')
 print('EXPORTED',dst)
elif not a.check:p.error('choose --check or --out')
