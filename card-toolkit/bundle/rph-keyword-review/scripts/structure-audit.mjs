#!/usr/bin/env node
// v3.0 — explicit offline replay, not a full RP-Hub runtime or AI obedience test.
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
const bool=(v,d=false)=>v==null?d:typeof v==='string'?v.toLowerCase()==='true':!!v;
const first=(o,...ks)=>{for(const k of ks)if(o[k]!=null)return o[k];};
export function compile(key){
 let s=String(key),flags='i';
 if(s.startsWith('/')&&s.lastIndexOf('/')>0){const n=s.lastIndexOf('/'),f=s.slice(n+1);if(/^[dgimsuvy]*$/.test(f)){s=s.slice(1,n);flags=f;}}
 flags=flags.replace(/g/g,'');if(!flags.includes('i'))flags+='i';
 return new RegExp(s,flags);
}
export function normalize(card){
 const d=card.data||card; let es=d.character_book?.entries??d.entries??[];
 if(!Array.isArray(es))es=Object.values(es);
 return {data:d,bookDepth:d.character_book?.scan_depth,entries:es.map((raw,i)=>{
  const e={...raw,...(raw.extensions||{})};const ks=first(e,'keys','key')??[];
  return {id:String(e.id??i),title:e.comment||e.name||String(e.id??i),content:String(e.content||''),
   enabled:bool(e.enabled,true)&&!bool(first(e,'disable','disabled')),constant:bool(e.constant),
   regex:bool(first(e,'use_regex','useRegex')),keys:Array.isArray(ks)?ks:typeof ks==='string'?ks.split(/[,，]/).map(x=>x.trim()).filter(Boolean):[],
   stringKeys:typeof ks==='string',depth:first(e,'scan_depth','scanDepth'),
   probability:Number(e.probability??100),useProbability:bool(first(e,'useProbability','use_probability'),true),raw:e};
 })};
}
export function audit(card,spec){
 const {entries:es,data,bookDepth}=normalize(card),issues=[],cases=[],coverage=new Set();
 const add=(severity,code,entry,message)=>issues.push({severity,code,entry,message});
 const ids=new Map(),titles=new Map();
 es.forEach(e=>{ids.set(e.id,(ids.get(e.id)||0)+1);titles.set(e.title,(titles.get(e.title)||0)+1);});
 for(const [id,n]of ids)if(n>1)add('error','duplicate-id',id,'条目id重复，回归引用有歧义');
 const ref=(name)=>{const byId=es.filter(e=>e.id===String(name));if(byId.length===1)return byId[0];const byTitle=es.filter(e=>e.title===String(name));return byTitle.length===1?byTitle[0]:null;};
 const dynamic=es.filter(e=>e.enabled&&!e.constant);
 for(const e of es.filter(e=>e.enabled)){
  if(!e.content.trim())add('error','empty-content',e.id,'启用条目正文为空');
  if(e.constant)continue;
  if(!e.keys.length)add('error','empty-keys',e.id,'非常驻条目无有效键');
  if(Number(e.depth)===0&&e.depth!=null)add('error','zero-scan-depth',e.id,'本回放模型下非常驻scanDepth=0不扫描；目标宿主需确认');
  if(e.stringKeys)add('review','string-keys',e.id,'字符串键已按逗号分割；比较导入前后键数组');
  if(e.useProbability&&e.probability!==100)add('review','probability',e.id,'概率条目只测候选匹配，不模拟摇号，必经节点需另验');
  for(const k of e.keys){
   if(typeof k!=='string'||!k.trim()){add('error','bad-key',e.id,'空键或非字符串');continue;}
   if(e.regex){
    try{if(compile(k).test(''))add('review','empty-match',e.id,'正则匹配空串，复核伪常驻');}catch(err){add('error','invalid-regex',e.id,err.message);}
    if(/\{\s*\d+\s*,\s+\d*\s*\}/.test(k))add('error','quantifier-space',e.id,'量词内疑似误加空白；确认意图后修成{m,n}');
    if(/[,，]/.test(k))add('review','comma-path',e.id,'验证/…/保护、正则开关、数组导入及编辑器保存往返，不一律判错');
   }
  }
 }
 const hit=(e,text)=>e.keys.some(k=>{if(typeof k!=='string'||!k)return false;try{return e.regex?compile(k).test(text):text.toLowerCase().includes(k.toLowerCase());}catch{return false;}});
 if(!spec){add('incomplete','no-cases',null,'缺场景与通路清单；静态健康不能证明世界书结构健康');return finish();}
 const profile=spec.profile||{};
 if(!profile.name||!Number.isInteger(profile.defaultScanDepth)||profile.defaultScanDepth<1||profile.currentUserIncluded!==true||profile.source!=='stored-content')add('incomplete','profile',null,'需声明宿主版本/假设、正整数默认扫描深度、当前玩家输入在窗内、扫描存储原文；不符合本模型的宿主需适配');
 const defaultDepth=profile.defaultScanDepth??Number(bookDepth??2);
 const checks=spec.scenarios||[];
 if(!checks.length)add('incomplete','no-scenarios',null,'未提供多轮/场景样本');
 const resolveList=(names,where)=>{const out=[];for(const name of names||[]){const e=ref(name);if(!e){add('error','unknown-reference',where,'引用不存在或有歧义：'+name);continue;}out.push(e);}return out;};
 for(const sc of checks){
  const history=[];
  if(sc.includeGreeting){if(typeof data.first_mes==='string')history.push({role:'assistant',content:data.first_mes});}
  for(const m of sc.history||[]){if(['user','assistant'].includes(m.role)&&typeof m.content==='string')history.push(m);else add('error','bad-history',sc.name,'history只接受user/assistant及字符串content');}
  if(!(sc.steps||[]).length)add('incomplete','empty-scenario',sc.name,'场景没有步骤');
  for(const [i,step]of(sc.steps||[]).entries()){
   const label=`${sc.name||'场景'}#${i+1}`;
   if(typeof step.user!=='string'){add('error','missing-user',label,'step.user必须是字符串');continue;}
   history.push({role:'user',content:step.user});
   const got=es.filter(e=>{
    if(!e.enabled)return false;if(e.constant)return true;
    const depth=e.depth==null?defaultDepth:Number(e.depth);
    if(!Number.isInteger(depth)||depth<0){add('error','invalid-depth',e.id,'扫描深度须为非负整数');return false;}
    return depth>0&&hit(e,history.slice(-depth).map(m=>m.content).join('\n'));
   });
   const expected=resolveList(step.expect,label),forbidden=resolveList(step.forbid,label);
   if(!expected.length&&!forbidden.length)add('incomplete','no-expectations',label,'没有独立预期，不能以命中结果反推预期');
   const missing=expected.filter(e=>!got.includes(e)),unexpected=forbidden.filter(e=>got.includes(e));
   for(const e of expected)coverage.add(e.id);
   for(const e of missing)add('error','required-missing',label,`需要但没召回：${e.id} ${e.title}`);
   for(const e of unexpected)add('error','forbidden-hit',label,`不应召回：${e.id} ${e.title}`);
   if(step.exact===true)for(const e of got.filter(e=>!e.constant&&!expected.includes(e)))add('error','unexpected-hit',label,`额外召回：${e.id} ${e.title}`);
   const chars=got.reduce((n,e)=>n+e.content.length,0);
   if(step.maxChars!=null&&chars>step.maxChars)add('error','budget',label,`${chars}字符超过该场景自定上限${step.maxChars}`);
   cases.push({name:label,hit:got.map(e=>e.id),chars,missing:missing.map(e=>e.id),forbidden:unexpected.map(e=>e.id)});
   // This assistant text is a fixture (or recorded message); no model call, no recursive injection.
   if(step.assistant!=null){if(typeof step.assistant==='string')history.push({role:'assistant',content:step.assistant});else add('error','bad-assistant',label,'assistant须为字符串');}
  }
 }
 const deferred=new Set();
 for(const item of spec.deferred||[]){const e=ref(item.entry);if(!e||!item.reason?.trim())add('error','bad-deferred',null,'暂缓项须引用真实条目并注明原因');else deferred.add(e.id);}
 for(const e of dynamic)if(!coverage.has(e.id)&&!deferred.has(e.id))add('incomplete','uncovered',e.id,'尚无需要时刻的正样本，也未注明暂缓原因');
 for(const route of spec.routes||[]){
  const e=ref(route.target);if(!e){add('error','route-target',null,'通路目标不存在：'+route.target);continue;}
  if(!route.need||!route.producer||!route.timing||!route.evidence)add('incomplete','route-description',e.id,'通路须说明需要时刻、生产者、时序、证据');
  if(route.dependsOn){const parents=resolveList(route.dependsOn,e.id);if(parents.includes(e)&&!route.externalEntry)add('error','self-bootstrap',e.id,'依赖自己才能产生首次入口且无外部入口声明');}
 }
 const routes=new Set((spec.routes||[]).map(r=>ref(r.target)?.id));
 for(const e of dynamic)if(!deferred.has(e.id)&&!routes.has(e.id))add('incomplete','no-route',e.id,'未说明该条目的实际供给通路（不限于任何一种架构）');
 // Deferred coverage is explicitly incomplete, never a silent waiver.
 if(deferred.size)add('incomplete','deferred',null,`${deferred.size}条暂缓，不能宣称全卡通过`);
 return finish();
 function finish(){const errors=issues.filter(x=>x.severity==='error').length,incomplete=issues.filter(x=>x.severity==='incomplete').length;return {version:'3.0',scope:'offline-candidate-replay',status:errors?'FAIL':incomplete?'INCOMPLETE':'SAMPLE_PASS',errors,incomplete,entries:es.length,dynamic:dynamic.length,testedDynamic:coverage.size,issues,cases,note:'SAMPLE_PASS只证明所给样本的候选匹配；不证明AI遵守契约、宿主保存/预算裁剪/概率/真实游玩或人工结构审查已通过。'};}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const [cardPath,specPath]=process.argv.slice(2);
 if(!cardPath){console.error('node structure-audit.mjs card.json [cases.json]');process.exitCode=2;}
 else try{const r=audit(JSON.parse(fs.readFileSync(cardPath,'utf8')),specPath?JSON.parse(fs.readFileSync(specPath,'utf8')):null);console.log(JSON.stringify(r,null,2));process.exitCode=r.errors?1:r.incomplete?2:0;}catch(err){console.error(err.stack);process.exitCode=1;}
}
