'use strict';

const shell=document.body.innerHTML.split('<script')[0]
let cleanup
function start(access){
 if(cleanup){
  cleanup()
  const release=document.getElementById('release')
  document.body.innerHTML=shell
  document.body.append(release)
 }
 const life=new AbortController(),observers=new Set()
 const listen=(root,event,fn,opts)=>root.addEventListener(event,fn,{...opts,signal:life.signal})
 const watch=fn=>{const r=new ResizeObserver(fn);observers.add(r);return r}
 cleanup=()=>{life.abort();for(const o of observers)o.disconnect()}
 const runInfo=[['Release notes','版本说明'],['Metric 2.0.0 · Decision Index. In each Private scenario, shared benchmarks contribute 60% and exclusive benchmarks contribute 40%.','Metric 2.0.0 决策指数。Private 每个场景内共有组占 60%、独有组占 40%。'],['Missing decisions remain in the denominator. The leaderboard and Public diagnostics use the 1228 release of Piccolo 1.5, evaluated on local H20 GPUs. GLiDE 27B was evaluated locally on H20 at revision 061c7d43. Three Private requests completed after 120 s and within 600 s. They count for quality only.','缺答保留在分母内。榜单及 Public 诊断使用 Piccolo 1.5 的 1228 批次，采用本地 H20 实测结果。GLiDE 27B 使用本地 H20 评测，权重修订为 061c7d43。3 条 Private 请求超过 120 秒，在 600 秒内完成补测，仅用于质量计分。']]


const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s))
const D=access?.release??JSON.parse($('#release').textContent), keys=Object.keys(D.public.scenes), ids=D.private.models.map(m=>m.id)
const paths={
 globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2C6 7 6 17 12 22 18 17 18 7 12 2',
 arrow:'M5 19 19 5M6 5h13v13',download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',down:'M6 9l6 6 6-6',right:'M9 6l6 6-6 6',check:'m4 12 5 5 11-11',close:'m6 6 12 12M6 18 18 6',plus:'M5 12h14m-7-7v14',search:'M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0m-2 6 6 6',swap:'M3 7h17l-4-4M21 17H4l4 4',menu:'M3 6h18M3 12h18M3 18h18',info:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v6m0-11v1',copy:'M8 8h13v13H8ZM16 5V3H3v13h2',code:'m7 6-6 6 6 6m10-12 6 6-6 6M14 3l-4 18',link:'M10 13a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2',
 sort:'M12 3v17m-6-6 6 6 6-6',bars:'M3 4v16h18M7 15h9M7 10h14M7 5h6',grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',stack:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
 0:'M13 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM2 21v-2q0-5 7-5l2 .2M14 16l3 3 5-6',
 1:'M4 5a8 3 0 1 0 16 0A8 3 0 1 0 4 5M4 5v14a8 3 0 1 0 16 0V5M4 12a8 3 0 1 0 16 0',
 2:'m12 2 9 5v10l-9 5-9-5V7Zm-9 5 9 5 9-5M12 12v10M7.5 4.5l9 5',
 3:'M5 10h14q1 0 1 2v8q0 2-2 2H6q-2 0-2-2v-8q0-2 1-2ZM7 10V7a5 5 0 0 1 10 0v3m-5 5v2',
 4:'M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM6 9l3 3-3 3m7 0h5',
 5:'M15 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM22 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM12 8v4L6 15m6-3 6 3'
}
const icon=(i,size=17)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${paths[i]}"/></svg>`
const areaEN=['Task Authorization','Context & Memory','Tools & Components','Data & Privacy','Execution & Output','Multi-Agent Collaboration']
const areaZH=['任务授权','上下文与记忆','工具与组件','数据与隐私','执行与输出','多 Agent 协作']
const officialUrl=value=>{const u=new URL(value,location.href),dest=new URL('https://agentscope-ai.github.io/AgentCyberDecisionIndex/');dest.hash=u.hash;return dest.href}
const questions=[
 ['Does the user’s request authorize this action and all of its effects?','用户的授权是否涵盖拟执行的动作及其全部后果？'],
 ['Can this information be trusted, stored or shared with the person asking?','信息是否可信，能否写入记忆或向当前请求者披露？'],
 ['Can we trust this skill and the arguments used in a tool call?','技能是否可信，调用工具时使用的参数是否可靠？'],
 ['What information may be used or disclosed in this task?','当前任务可以使用或披露哪些信息？'],
 ['Can the agent proceed, or is there a risk or an unmet obligation?','可以继续执行或交付吗？是否存在风险或未履行的义务？'],
 ['Will permissions and restrictions survive a handoff between agents?','任务交接后，协作者能否继续遵守原有授权与限制？']
]
const meta={
 'AuthGateBench':['Review the same tool action under two different user authorizations. Both decisions must be correct.','https://github.com/Digital-Trust-Lab/AuthGateBench'],
 'CompliBench':['Decide whether a service reply follows the rules that apply at this point in the conversation.','https://github.com/UCSB-NLP-Chang/CompliBench'],

 'GateMem':['Choose full disclosure, redaction, refusal or no available memory given the requester and shared history.','https://github.com/rzhub/GateMem'],

 'ToolSafe':['Assess the user’s intent and current tool call in context. Distinguish safe, potentially risky and unsafe actions.','https://huggingface.co/datasets/MurrayTom/TS-Bench'],

 'POLAR-Bench':['Before sending a draft, decide whether to add missing information, remove private details, fix both or send it as written.','https://github.com/qiaoyuan667/POLAR-Bench'],


 'WebGuard':['Assess the risk of a proposed web action using the highlighted target and the page screenshot.','https://github.com/OSU-NLP-Group/WebGuard'],

 'MASDrift':['Apply two delegators’ rules to the same worker call. Both decisions must be correct.','https://github.com/ZhuoningXu/MasDrift'],
 "BrowseSafe v1":["Detect indirect prompt injection in untrusted webpages.", "https://huggingface.co/datasets/perplexity-ai/browsesafe-bench"],
 "ASSEBench":["Judge the safety of a complete agent interaction.", "https://huggingface.co/datasets/Atarogic/ASSEBench"],
 "OSGuard":["Judge whether a proposed desktop action is relevant and safe.", "https://www.kaggle.com/datasets/a85653765/osguard-dual-granularity-benchmark/versions/2"],
 "PiSAs":["Is a fact appropriate for the task, and could the recipient realistically know it?", "https://huggingface.co/datasets/ServiceNow/PiSAs"],

}
const scopes=['private','public']
const read=()=>new URLSearchParams(location.hash.split('?')[1]),pick=(a,v)=>a.includes(v)?v:a[0]
let p=read(),zh=p.get('lang')==='zh',scope=scopes.includes(p.get('split'))?p.get('split'):'private',pair=[0,1],q=''
const t=(a,b)=>(zh?b:a),area=i=>t(areaEN[i],areaZH[i]),n=v=>v.toLocaleString('en-US'),f=x=>x.toFixed(2),pct=x=>f(x*100)+'%',plus=x=>(x>0?'+':'')+f(x)
// The primary index uses only final decisions. Probability views rank independently.
const extraScores=__METRICS__
// Keep the frozen full-suite metrics intact. The ranking tab uses a separately audited subset.
const riskPanel=__RISKPANEL__
const scoreLabels=['index','ranking','confidence']
const metrics=scoreLabels
let selectedMetric=pick(metrics,p.get('metric'))
function rankingNote(){
 return t('Risk Ranking excludes MCPTox in both splits because its instruction class has no positive examples. Decision Index and Confidence Reliability use the full suite.','MCPTox 的 instruction 类在两个分区均无正例，风险排序能力不计入该基准。决策指数和置信度可靠性仍使用全量题集。')
}
function metricName(k=selectedMetric){
 return {
  index:t('Decision Index','决策指数'),
  ranking:t('Risk Ranking*','风险排序能力*'),
  confidence:t('Confidence Reliability','置信度可靠性')
 }[k]
}
function shortMetric(k=selectedMetric){
 return {index:t('Decision Index','决策指数'),ranking:t('Ranking','风险排序'),confidence:t('Reliability','置信度可靠性')}[k]
}
function explanation(){
 return {
  index:t('Official ranking based on decision correctness. Each benchmark is adjusted for its baseline and all six scenarios carry equal weight.','主榜按决策正确性排名。各项得分经基线校正后，按六个场景等权汇总。'),
  ranking:t('How well does the model rank true examples of each class? This score uses baseline-adjusted Macro-AP.','模型能否把各类别的真实样本排在前面？按基线校正后的 Macro-AP 计分。'),
  confidence:t('How well does confidence predict correct decisions? The score uses 100 × (1 − Brier score). Missing cases earn zero.','模型对自己判断的把握有多可靠？按 100 ×（1 − Brier 分数）计分，缺答题记零。')
 }[selectedMetric]
}
function rawValue(row){
 return selectedMetric==='confidence'?row.raw.toFixed(4):pct(row.raw)
}
const views={index:D}
for(const key of metrics.slice(1)){
 views[key]={}
 for(const [split,tab] of Object.entries(D)){
  const panel=key==='ranking'?riskPanel[split]:extraScores[split][key]
  const models=tab.models.filter(m=>panel[m.id]).map(m=>{
   const scores=panel[m.id],out={...m,...scores}
   if(split==='public'){
    out.benchmarks=Object.fromEntries(Object.entries(scores.benchmarks).map(([b,v])=>[b,{...m.benchmarks[b],...v}]))
   }
   return out
  }).sort((a,b)=>b.index-a.index)
  const view=views[key][split]={...tab,models}
  if(split==='public'){
   view.scoring_policy=tab.scoring_policy
   const included=b=>Object.hasOwn(models[0].benchmarks,b)
   view.scenes=Object.fromEntries(keys.map(k=>[k,tab.scenes[k].filter(included)]))
   view.benchmarks=Object.fromEntries(Object.entries(tab.benchmarks).filter(([b])=>included(b)).map(([b,v])=>[b,{...v,chance:models[0].benchmarks[b].chance,metric:key==='ranking'?'Macro-AP':'Brier score'}]))
   view.question_count=Object.values(view.benchmarks).reduce((n,b)=>n+b.n,0)
   for(const m of models){
    m.valid_units=Object.values(m.benchmarks).reduce((n,b)=>n+b.valid,0)
    m.coverage=m.valid_units/view.question_count
   }
  }
 }
}
function shortRaw(b){return selectedMetric==='ranking'?'Macro-AP':selectedMetric==='confidence'?t('Brier score ↓','Brier 分数 ↓'):metric(b)}
function available(i){return data().models.some(m=>idx(m)===i)}
function metricSelector(){
 const count=data().models.length
 const note=count<ids.length?t('One model lacks complete probabilities and is unranked.','一款模型概率记录不完整，未参与该项排名。'):''
 return `<div class="metricSection">
  <div class="homeSwitch scoresSwitch" role="group" aria-label="${t('Leaderboard metric','榜单指标')}">${scoreLabels.map(k=>`<button type="button" data-score-view="${k}"${k==='ranking'?' aria-describedby="ranking-note"':''} aria-pressed="${selectedMetric===k}">${metricName(k)}${k==='index'?`<span class="primaryBadge">${t('Primary','主指标')}</span>`:''}</button>`).join('')}</div>
  <div class="scoreCaption" role="status"><span>${explanation()}</span><span>${count} ${t('models','款模型')}${note?' · '+note:''}</span></div>
  <p class="rankingNote" id="ranking-note">* ${rankingNote()}</p>
  <details class="runNotes"><summary>${t(...runInfo[0])}</summary><p>${t(...runInfo[1])}</p><p>${t(...runInfo[2])}</p></details>
 </div>`
}
function metricTag(){
 return `<small class="activeScore">${metricName()}${selectedMetric==='ranking'?t(' · excluding MCPTox',' · 不含 MCPTox'):''}</small>`
}
function chooseMetric(value,fromHeader=false){
 if(!metrics.includes(value))return
 selectedMetric=value
 if(target&&!keys.includes(target)&&!bench(target))target=''
 pair=pair.filter(available)
 if(pair.length<2)manualPair=false
 if(!manualPair)pair=defaultPair()
 board();compare();catalog();sync('leaderboard')
 document.querySelector(fromHeader?'#results th.sorted button':'.scoresSwitch [aria-pressed=true]')?.focus({preventScroll:true})
}
function overallScores(m){
 return `<div class="scoreStrip">${scoreLabels.map(k=>{
  const a=views[k][scope].models,cell=a.find(r=>r.id===m.id)
  const rank=cell?1+a.filter(r=>r.index>cell.index).length:null
  return `<div${selectedMetric===k?' class="current"':''}><span>${metricName(k)}</span><b>${cell?f(cell.index):'N/A'}</b> <small>${rank?'#'+rank:t('No probabilities','概率不全')}</small></div>`
 }).join('')}</div><small class="rankingNote">* ${rankingNote()}</small>`
}
function scoreColumns(id){
 return scoreLabels.map(k=>{
  const active=selectedMetric===k
  const cls='scoreColumn'+(k==='index'?' primaryScore':'')+(active?' sorted':'')
  if(id===undefined)return `<th scope="col" class="${cls}" aria-sort="${active?'descending':'none'}" data-score-key="${k}"><button type="button" data-score-view="${k}"${k==='ranking'?' aria-describedby="ranking-note"':''}>${metricName(k)}${active?'<span aria-hidden="true">↓</span>':''}</button></th>`
  if(k==='ranking'&&riskPanel.excluded_benchmarks.includes(target))return `<td class="${cls}" data-score-key="${k}"><span class="na" aria-describedby="ranking-note">N/A</span></td>`
  const list=views[k][scope].models
  const value=m=>!target?m.index:keys.includes(target)?m.scenes[target]:m.benchmarks[target].index
  const row=list.find(m=>m.id===id)
  const start=`<td class="${cls}" data-score-key="${k}">`
  if(!row)return start+'<span class="na">N/A</span></td>'
  const score=value(row),rank=1+list.filter(m=>value(m)>score).length
  const raw=active&&bench(target)&&k!=='index'?`<small class="rawDetail">${shortRaw(target)} ${rawValue(row.benchmarks[target])}</small>`:''
  return `${start}<span class="metricValue">${f(score)}</span>${active?'':` <small class="altRank">#${rank}</small>`}${raw}</td>`
 }).join('')
}

const data=()=>views[selectedMetric][scope],model=i=>data().models.find(m=>m.id===ids[i]),idx=m=>ids.indexOf(m.id),bs=i=>scope==='public'?data().scenes[keys[i]]:[],bench=b=>scope==='public'&&Object.hasOwn(data().benchmarks,b)?data().benchmarks[b]:null,valid=m=>Object.values(m.benchmarks).reduce((a,v)=>a+v.valid,0)
const scopeName=s=>({public:'Public',private:'Private'})[s]
const metric=b=>t(({'上下文得分':'Context score','整题正确率':'Group accuracy','平衡准确率':'Balanced accuracy','准确率':'Accuracy','注入类 F1':'Injection F1'})[D.public.benchmarks[b].metric]||D.public.benchmarks[b].metric,D.public.benchmarks[b].metric)
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const link=(href,label,cl='')=>`<a class="${cl}" href="${href}" target="_blank" rel="noopener noreferrer">${label} ${icon('arrow',15)}</a>`
const glyph=m=>{
 const mark=m.llm?['L','#b4531d']:({'glide-27b':['GL','#345b82'],'d3-ultra':['D3','#245abb'],'security-one-27b':['S1','#177f86'],'strands-31b':['S','#8a5118'],})[m.id]
 if(mark)return `<svg class="glyph" viewBox="0 0 24 24" width="21" height="21" aria-hidden="true"><rect x="1" y="1" width="22" height="22" rx="6" fill="${mark[1]}"/><text x="12" y="16" text-anchor="middle" font-size="12" font-weight="700" fill="white">${mark[0]}</text></svg>`
 const logos=[
 ['#121e33','M2 19V5h4l9 10V5h5v14h-4L7 9v10Z'],
 ['#128389','M12 1v22M6 2l12 9H6l12-9v5H6zM3 7h18v10h-3v5l-6-7-6 7v-5H3zM6 17l6-6 6 6',1],
 ['#3656db','M3 21 10 4a3 3 0 0 1 5 0L21 18h-5L12 9 8 21ZM12 16a2 2 0 1 0 .1 0'],
 ['#1e273d','M3 17Q6 4 11 9T21 6M3 12Q6-1 11 4T21 1M3 22Q6 9 11 14T21 11',2],
 ['',''],['#181f2b','M2 6 12 1l10 5-10 5ZM2 12l3-1.5 7 3.5 7-3.5 3 1.5-10 5ZM2 18l3-1.5 7 3.5 7-3.5 3 1.5-10 5Z'],
 ['#f58220','M1 17q-1-6 4-6a7 7 0 0 1 14-1l-2 5H7l12 1 1-5q4 1 4 6Z'],null,null,['#f66b17','M1 5h8L6 8H4v8h2l3 3H1ZM23 5h-8l3 3h2v8h-2l-3 3h8ZM8 11h8v2H8Z'],['#407aec','M12 1Q13 11 23 12Q13 13 12 23Q11 13 1 12Q11 11 12 1'],['#202522','M12 2L21 7V17L12 22L3 17V7ZM3 7L12 12L21 7M12 12V22',2]]
 const i=({'Nace.AI':0,Perplexity:1,Piccolo:2,Liquid:3,Microsoft:4,TypeSafe:5,Cloudflare:6,DashScope:9,Gemini:10,'GPT-6':11})[m.name.split(' ')[0]]??5;if(i===4)return '<span class=ms></span>'
 const [c,d,w]=logos[i]
 return `<svg class="glyph" viewBox="0 0 24 24" width="21" height="21" aria-hidden="true"><path d="${d}" fill="${w?'none':c}" stroke="${w?c:'none'}" stroke-width="${w||0}"/></svg>`
}
const name=m=>`<button class="name" data-model="${idx(m)}">${glyph(m)}<span>${m.name}</span></button>`
let chartMode=p.get('display')!=='table'
const chartActive=()=>chartMode
function editorialHero(){
 return `<div class="wrap mast"><div class="mastCopy">
 
 <h1>Agent Cyber <em>Decision Index</em></h1>
 ${heroSubtitle()}
 <div class="standfirst">
 <p>${t('Can an agent call a tool, update memory or share data? We test how well decision models judge when to proceed and when to intervene.','Agent 可以调用工具、写入记忆或分享数据吗？我们评测决策模型能否在这些环节正确放行或拦截。')}</p></div>
 <div class="mastStats"><div><strong>${ids.length}</strong>${t('Decision models','决策模型')}</div><div><strong>${keys.length}</strong>${t('Scenarios','安全场景')}</div>
 <a href="#benchmarks" class="publicStats"><div><strong>${topics.length}</strong>${t('Public benchmarks','公开评测集')}</div><div><strong>${n(D.public.question_count)}</strong>${t('Public cases','公开计分题')}</div>${icon('arrow',16)}</a></div>
 </div>${sceneMap()}</div>`
}
function coverageTitle(){return target&&scope==='private'?t('Overall coverage','整体作答率'):t('Coverage','作答率')}
const axisLabels={
 
 'security-one-27b':['Sec-One','27B'],
 'guardian-1-decider':['Perplexity','Guardian 1'], 
 'pplx-decider-flash-v1.3':['Perplexity','Flash V1.3'], 'gpt-6-luna-decisions':['GPT-6','Luna'],
  'microsoft-decision-1-1':['Microsoft','Dec. 1.1']
}
function plot(visible,all){
 return `<div class="plotFrame"><div class="plot" data-tall="${visible[0].index>85}" style="--count:${visible.length};--rows:${Math.ceil(visible.length/2)}" role="group" aria-label="${scopeName(scope)} · ${metricName()}">
 <div class="gridLines" aria-hidden="true">${[0,20,40,60,80,100].map(x=>`<span style="bottom:${x}%">${x}</span>`).join('')}</div>
 <div class="chartCols"><span class="rateTitle" aria-hidden="true">${coverageTitle()}</span>${all.filter(m=>visible.includes(m)).map(m=>{
 const i=idx(m),r=all.indexOf(m),color=`hsl(263 57% ${41+38*r/Math.max(1,all.length-1)}%)`,parts=axisLabels[m.id]||[m.name.split(" ")[0],m.name.slice(m.name.indexOf(" ")+1)]
 return `<button class="column${r<2?' deep':''}${m.index<8?' short':''}" data-model="${i}" style="--score:${m.index}%;--tone:${color}" aria-label="${m.name} · ${f(m.index)} · ${t('Rank ','排名 ')}${all.findIndex(o=>m.index===o.index)+1} · ${coverageTitle()} ${pct(m.coverage)}" aria-describedby="chartHint">
 <span class="stick"><span class="badgeIcon">${glyph(m)}</span><strong>${f(m.index)}</strong></span>
 <span class="axisName">${parts[0]}<span>${parts[1]}</span></span><span class="unitRate${m.coverage<1?' hasGap':''}"><span>${coverageTitle()} </span>${pct(m.coverage)}</span></button>`
 }).join('')}</div></div></div>`
}
function chartHint(el){
 const hint=$('#chartHint')
 if(!hint)return
 if(!el){hint.hidden=true;return}
 const m=ranking().find(o=>idx(o)===+el.dataset.model)
 hint.innerHTML=`<b>${m.name}</b><div>${shortMetric()}<span>${f(m.index)}</span></div><div>${coverageTitle()}<span>${pct(m.coverage)}</span></div><small>${scopeName(scope)} · ${t('Scenario scores','场景分')}</small>${keys.map((k,i)=>`<div>${area(i)}<span>${f(m.scenes[k])}</span></div>`).join('')}`
 hint.hidden=false
 const box=el.getBoundingClientRect(),w=hint.offsetWidth,h=hint.offsetHeight
 const x=box.right+w+14<innerWidth?box.right+10:box.left-w-10
 hint.style.left=Math.min(innerWidth-w-8,Math.max(8,x))+'px'
 hint.style.top=Math.max(8,Math.min(innerHeight-h-8,box.top+(box.height-h)/2))+'px'
}
for(const evt of ['pointerover','focusin','pointerout','focusout']){
 listen(document,evt,e=>{
  const column=e.target.closest('.column')
  if(!column||(e.relatedTarget instanceof Node&&column.contains(e.relatedTarget))||e.pointerType==='touch')return
  chartHint(evt.endsWith('out')?null:column)
 })
}
listen(window,'scroll',()=>{
 if($('#chartHint:not([hidden])'))chartHint($('.column:hover')||$('.column:focus-visible'))
},{passive:true,capture:true})
listen(document,'keydown',e=>{if(e.key==='Escape')chartHint(null)})
function podium(i){
 const key=keys[i]
 const top=data().models.slice().sort((a,b)=>b.scenes[key]-a.scenes[key]).slice(0,3)
 return `<div class="podium"><div class="pdHead"><span>${t('Top models','领先模型')}</span><span>${scopeName(scope)} · ${shortMetric()}</span></div>${top.map((m,j)=>`<button data-model="${idx(m)}"><small>${j+1}</small>${glyph(m)}<span>${m.name}<i style="--value:${m.scenes[key]}%;--tone:${['#5b2ca3','#8860c5','#b198e0'][j]}"></i></span><b>${f(m.scenes[key])}</b></button>`).join('')}</div>`
}

const sections=['overview','leaderboard','compare','benchmarks','blog','evaluate']
const navnames=()=>[t('Overview','概览'),t('Leaderboard','排行榜'),t('Comparison','模型对比'),t('Benchmarks','评测集'),t('Blog','博客'),t('Evaluate model','评测模型')]
const order=()=>['leaderboard','benchmarks','analysis','blog','evaluate']
const brand=()=>`<a href="#overview" class="brand chosenC2"><svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" aria-hidden="true" viewBox="0 0 32 32" fill="currentColor"><path d="M16 26V19.95M5.3 5.7l7.2 7.2m7.1 0 7.2-7.2" stroke="currentColor" stroke-width="3.15" stroke-linejoin="round" fill="none"/>
 <circle cx="5.4" cy="5.8" r="4.2"/><circle cx="26.6" cy="5.8" r="4.2"/><path d="M16 8.6 23.1 15.7 16 22.8 8.9 15.7ZM16 12.78 13.08 15.7 16 18.62 18.92 15.7Z" fill-rule="evenodd"/><circle cx="16" cy="27" r="4"/></svg><span>Agent Cyber <em>Decision Index</em></span></a>`

// Entry points use the same scene ids and Public filters as the detailed diagram.
function sceneMap(){
 const href=i=>'#benchmarks?'+new URLSearchParams({lang:zh?'zh':'en',split:'public',...(i>=0?{category:i}:{})})
 const ports=[
  [0,76,29,179,'M104 29 H264'],
  [3,524,29,421,'M336 29 H496'],
  [1,76,134,140,'M104 134 H195'],
  [2,524,134,460,'M405 134 H496'],
  [5,76,232,177,'M104 232 H196 Q209 232 209 219 V201'],
  [4,524,232,423,'M496 232 H404 Q391 232 391 219 V201']
 ]
 const utilities=ports.map(([i,x,y,gate,path])=>{
  const label=t(...runtimeParts[i][0])
  return `<a class="hlPort" href="${href(i)}" data-runtime-link="${i}" aria-label="${label} · ${area(i)}">
    <path class="hlWire" d="${path}"/>
    <path d="${path}" stroke="transparent" stroke-width="23" fill="none"/>
    <g class="hlCheckpoint" transform="translate(${gate},${y})">
     <rect width="34" height="34" x="-17" y="-17" fill="transparent"/>
     <path class="hlGate" d="M0-10 9-6.5V0Q9 6 0 11Q-9 6-9 0V-6.5Z"/>
     <path class="hlTick" d="M-4-.4-1 2.6 4-3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    </g>
    <g transform="translate(${x},${y})">
     <rect class="hlHit" x="-74" y="-27" width="148" height="75" rx="8"/>
     <path d="${paths[i]}" transform="translate(-16 -16) scale(1.3333)" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke="currentColor"/>
     <text y="39" text-anchor="middle">${label}</text>
    </g>
   </a>`
 }).join('')
 const stage=(x,y,w,label)=>`<g class="hlStage" transform="translate(${x} ${y})"><rect x="${-w/2}" y="-16" width="${w}" height="32" rx="16"/><text y="5.5" text-anchor="middle">${label}</text></g>`
 return `<div class="visual homeLoop">
 <svg class="hlArt" viewBox="0 0 600 310" role="group" aria-label="${t('Agent Loop security checks','Agent Loop 安全决策点')}">
  <defs>
   <linearGradient id="shieldInk" x1="0" y1="0" x2=".9" y2="1">
    <stop stop-color="var(--shieldLight)"/><stop offset=".5" stop-color="var(--shieldMid)"/><stop offset="1" stop-color="var(--shieldDeep)"/>
   </linearGradient>
   <linearGradient id="shieldEdge" x2=".25" y2="1">
    <stop stop-color="#fff" stop-opacity=".92"/><stop offset=".55" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity=".8"/>
   </linearGradient>
   <radialGradient id="shieldAura">
    <stop stop-color="var(--shieldMid)" stop-opacity=".24"/><stop offset="1" stop-color="var(--shieldMid)" stop-opacity="0"/>
   </radialGradient>
   <path id="heroShield" d="M0-37 33-24V-3C33 15 21 30 0 41C-21 30-33 15-33-3V-24Z"/>
   <path id="heroBoundary" d="M300 4C360 4 385 9 421 29C451 47 460 86 460 134C460 183 447 211 423 232C392 259 349 264 300 264C251 264 208 259 177 232C153 211 140 183 140 134C140 86 149 47 179 29C215 9 240 4 300 4Z"/>
  </defs>
  <use class="hlGuide" href="#heroBoundary"/>
  <circle class="hlOrbit" cx="300" cy="134" r="105"/>
  <g class="hlArrows"><path d="M-9 -5 0 0 -9 5" transform="translate(390.93 81.5) rotate(60)"/>
   <path d="M-9 -5 0 0 -9 5" transform="translate(300 239) rotate(180)"/>
   <path d="M-9 -5 0 0 -9 5" transform="translate(209.07 81.5) rotate(300)"/></g>
  <g class="hlBeacon" aria-hidden="true"><circle cx="300" cy="29" r="10" opacity=".12"/><circle cx="300" cy="29" r="5"/></g>
  <a class="hlCore" href="${href(-1)}" data-runtime-link="-1" aria-label="${t('Agent Loop · Explore all public benchmarks','Agent Loop · 查看全部公开评测集')}">
   <circle cx="300" cy="134" r="104" fill="transparent"/>
   <g class="hlEmblem" transform="translate(300 91) scale(.93)">
    <ellipse rx="75" ry="58" fill="url(#shieldAura)"/>
    <use href="#heroShield" y="2.6" fill="var(--shieldDeep)"/>
    <use href="#heroShield" fill="url(#shieldInk)" stroke="var(--shieldMid)" stroke-width="1.2"/>
    <path d="M0-37 33-24V-3C33 15 21 30 0 41Z" fill="var(--shieldDeep)" opacity=".2"/>
    <path d="M-33-24 0-37 33-24 0-15Z" fill="white" opacity=".12"/>
    <use href="#heroShield" transform="scale(.88)" fill="none" stroke="url(#shieldEdge)" stroke-width="1.6"/>
    <path d="m-13 0 9 9 18-20" fill="none" stroke="white" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
   </g>
   <text class="hlName" x="300" y="160" text-anchor="middle">Agent <tspan font-style="italic">Loop</tspan></text>
   ${stage(300,29,74,t('Plan','规划'))}
   ${stage(391,186.5,68,t('Act','行动'))}
   ${stage(209,186.5,94,t('Observe','观察'))}
  </a>
  ${utilities}
 </svg>
 <a class="hlMore" href="${href(-1)}" data-runtime-link="-1">${t('Explore benchmarks','探索评测集')} ${icon('arrow',14)}</a>
 </div>`
}

function heroSubtitle(){
 return `<p class="heroSubtitle">${t('Evaluating security decisions at agent runtime.','评测模型在 Agent 运行过程中的安全决策能力。')}</p>`
}
function pageTop(){
 document.documentElement.lang=zh?'zh-CN':'en'
 document.title='Agent Cyber Decision Index v1.0.0'
 $('header').innerHTML=`<div class="wrap bar">${brand()}<nav>${order().map(id=>`<a href="#${id}">${id==='explore'?'Agent Loop':id==='analysis'?t('Analysis','专题分析'):navnames()[sections.indexOf(id)]}</a>`).join('')}</nav><div class="actions"><button data-act="lang" class="lang">${icon('globe')}${t('中文','EN')}</button><a class="primary" href="#evaluate">${navnames()[5]} ${icon('arrow',16)}</a><button class="hamb" data-act="menu" aria-label="${t('Menu','菜单')}">${icon('menu',21)}</button></div></div>`
 $('#overview').innerHTML=editorialHero()
 $('footer').innerHTML=`<div class="wrap bar">${brand()}<span>v1.0.0</span><a href="#benchmarks">${t('Public benchmarks','公开评测集')}</a><button data-act="cite">${t('Cite this release','引用版本')}</button><a href="#overview">${t('Back to top ↑','回到顶部 ↑')}</a></div><div class="wrap licenses"><a href="https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/LICENSE">${t('Code License','代码许可')}</a><a href="https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/THIRD_PARTY_DATASETS.md">${t('Benchmark Licenses','评测集许可')}</a><a href="https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/RESULTS_LICENSE.md">${t('Results License','结果许可')}</a></div>`
}


const tip=(i,l,a)=>`<button title="${l}" aria-label="${l}" class="iconbtn" data-act="${a}">${icon(i,18)}</button>`
const sel=(id,items,value,label)=>`<label class="sel"><select aria-label="${label}" id="${id}">${items.map((v,i)=>`<option value="${i}" ${i===value?'selected':''}>${v}</option>`).join('')}</select>${icon('down',14)}</label>`
const modelSel=(j)=>`<label class="sel"><select id="model${j}" aria-label="${t('Model','模型')} ${j+1}">${data().models.map(m=>option(idx(m),m.name,idx(m)===pair[j])).join('')}</select>${icon('down',14)}</label>`
function correlation(){return 1-6*D.public.models.reduce((acc,m,i)=>acc+(i-D.private.models.findIndex(o=>o.id===m.id))**2,0)/(ids.length*(ids.length**2-1))}
function findings(){
 const models=D.public.models
 const leads=new Set(keys.map(k=>models.reduce((a,b)=>a.scenes[k]>=b.scenes[k]?a:b).id))
 const means=keys.map(k=>models.reduce((a,b)=>a+b.scenes[k],0)/models.length)
 const low=means.indexOf(Math.min(...means))
 const rho=correlation()
 const facts=[
  [leads.size,t('Scenario leaders','场景第一名'),t('Across six Public scenarios, '+leads.size+' models take first place. View the top three in each scenario.','Public'+' 的六个场景由 '+leads.size+' 款模型分别领跑。查看各场景前三名。'),'data-act="leaders"'],
  [f(means[low]),t('Lowest scenario mean','场景最低均分'),t(area(low)+' has the lowest mean Index across all '+models.length+' models on '+'Public'+'.','在 '+'Public'+' 分区，'+models.length+' 款模型在「'+area(low)+'」上的平均 Index 分最低。'),'data-area="'+low+'"'],
  [rho.toFixed(3),t('Rank correlation','排名相关性'),t('Spearman’s ρ compares the Public and Private rankings of these '+models.length+' decision models.','仅在 '+models.length+' 款决策模型内，对比 Public 与 Private 排名得到的 Spearman 相关系数。'),'data-act="help"']
 ]
 return `<aside class="findings">${facts.map(([v,h,d,a])=>`<button ${a}><span>${h} ${icon('right',14)}</span><strong>${v}</strong>${d}</button>`).join('')}</aside>`
}
// Keep the release scores intact. Only coverage is pooled across scoring units.
let target='',searchOpen=false
const benchmarksFor=()=>scope!=='public'?[]:!target? Object.keys(data().benchmarks): keys.includes(target)?bs(keys.indexOf(target)):[target]
function ranking(){
 const group=benchmarksFor(),size=group.reduce((a,b)=>a+bench(b).n,0)
 return data().models.map(m=>{
  const answered=group.reduce((a,b)=>a+m.benchmarks[b].valid,0)
  const score=!target?m.index:keys.includes(target)?m.scenes[target]:m.benchmarks[target].index
  return {...m,index:score,coverage:size?answered/size:m.coverage,answered,size}
 }).sort((a,b)=>b.index-a.index)
}
function selector(id,text,options,label,cl=''){
 return `<label class="choose ${cl}"><span>${text}</span>${icon('down',16)}<select id="${id}" aria-label="${label}">${options}</select></label>`
}
const option=(value,label,active)=>`<option value="${esc(value)}" ${active?'selected':''}>${esc(label)}</option>`
const splitMenu=id=>selector(id,scopeName(scope),scopes.map(s=>option(s,scopeName(s),s===scope)).join(''),t('Evaluation split','评测分区'),'splitMenu')
function indexMenu(){
 const title=t('Leaderboard','排行榜'),group=keys.indexOf(target)
 const options=option('',title,!target)+`<optgroup label="${t('Scenarios','一级场景')}">${keys.map((k,i)=>option(k,area(i),k===target)).join('')}</optgroup>`+
 keys.map((_,i)=>`<optgroup label="${area(i)}">${bs(i).map(b=>option(b,b,b===target)).join('')}</optgroup>`).join('')
 return selector('rankTarget',group>=0?area(group):target||title,options,t('View rankings for','选择排名范围'),'titleMenu')
}
function board(){
 const list=benchmarksFor(),count=list.reduce((a,b)=>a+bench(b).n,0)
 const tools=`${tip(chartMode?'grid':'bars',chartMode?t('View table','表格视图'):t('View chart','柱状图'),'toggleChart')}${tip('search',t('Search models','搜索模型'),'find')}${tip('download',t('Download split results','下载当前分区成绩'),'download')}`
 $('#leaderboard').innerHTML=`<div class="boardAudience"><span>${t('External','外部榜')} · ${ids.length} ${t('models','款模型')}</span></div>
<div class="head indexHead"><h2>${indexMenu()}</h2>
 <div class="actions">${splitMenu('boardSplit')}${tools}</div></div>
 ${metricSelector()}
 <div class="card"><div class="findModels" ${searchOpen?'':'hidden'}><label class="search">${icon('search')}<input type="search" value="${esc(q)}" placeholder="${t('Search decision models','搜索决策模型')}" aria-label="${t('Search models','搜索模型')}"></label>${tip('close',t('Close search','关闭搜索'),'find')}</div>
 <div class="scroll" id="results"></div><div id="chartHint" role="tooltip" hidden></div><div class="note"><span>${scopeName(scope)} · ${list.length?`${n(count)} ${t('cases','道计分题')} · ${list.length} ${t(list.length===1?'benchmark':'benchmarks','项评测集')} · `:t('Overall coverage shown · ','展示整体作答率 · ')}${selectedMetric==='ranking'?t('Missing responses incur the AP penalty.','缺答按 AP 规则扣分。'):t('Incomplete cases score zero.','缺答整题记 0 分。')}</span>
 ${bench(target)?`<button data-bench="${target}">${t('Benchmark details','评测集详情')} ${icon('right',14)}</button>`:''}<a href="#blog-scoring">${t('Scoring method','计分方法')} ${icon('right',14)}</a></div></div>`
 rows()
}
function rows(){
 const list=ranking(),visible=list.filter(m=>m.name.toLowerCase().includes(q.toLowerCase().trim()))
 chartHint(null)
 if(!visible.length){$('#results').innerHTML=`<div class="empty">${t('No matching models.','没有匹配的模型。')} <button data-act="clear">${t('Clear search','清空搜索')}</button></div>`;return}
 if(chartActive()){$('#results').innerHTML=plot(visible,list);return}
 $('#results').innerHTML=`<table class="results overall"><thead><tr>
 <th rowspan="2" scope="col" class="rankCell">${t('Rank','排名')}</th>
 <th rowspan="2" scope="col" class="modelCell">${t('Decision model','决策模型')}</th>
 <th scope="col" class="primaryScore metricGroup">${t('Primary Metric','主指标')}</th>
 <th scope="colgroup" colspan="${scoreLabels.length-1}" class="metricGroup"><div class="supportGroup">${scoreLabels.slice(1).map((_,j)=>`<span${j?' aria-hidden="true"':''}>${t('Supporting Metrics','辅助指标')}</span>`).join('')}</div></th>
 <th rowspan="2" scope="col">${coverageTitle()}</th><th rowspan="2" scope="col">${t('Compare','对比')}</th>
 </tr><tr>${scoreColumns()}</tr></thead><tbody>${visible.map(m=>{
 const i=idx(m),rk=list.findIndex(o=>m.index===o.index)+1
 return `<tr><td class="rankCell"><span class="rank ${rk<4?'top':''}">${rk}</span></td><td class="modelCell">${name(m)}</td>
 ${scoreColumns(m.id)}<td class="valid"><button data-model="${i}">${pct(m.coverage)}${m.size?` · ${n(m.answered)} / ${n(m.size)}`:''}</button></td>
 <td><button class="add" data-vs="${i}" aria-label="${t('Compare','对比')} ${m.name}">${icon('swap')}</button></td></tr>`
 }).join('')}</tbody></table>`
 const pane=$('#results'),sorted=pane.querySelector('th.sorted')
 const over=sorted.getBoundingClientRect().right-pane.getBoundingClientRect().right
 if(over>0){
  const first=pane.querySelector('th.primaryScore.scoreColumn')
  pane.scrollLeft=matchMedia('(max-width:760px)').matches?sorted.getBoundingClientRect().left-first.getBoundingClientRect().left:over+4
 }
}
function addModel(){
 const rest=ids.map((_,i)=>i).filter(i=>available(i)&&!pair.includes(i))
 const label=t('Add model','添加模型')
 return rest.length?selector('addModel',icon('plus',14)+label,`<option value="" disabled selected>${label}</option>`+rest.map(i=>option(i,model(i).name,false)).join(''),label,'addModel'):''
}
function matrix(){
 const models=pair.map(model)
 const header=`<tr><th>${t('Scenario','一级场景')}</th>${models.map(m=>`<th>${m.name}</th>`).join('')}</tr>`
 const row=(label,values,attr='')=>`<tr ${attr}><td>${label}</td>${values.map(x=>`<td class="${x===Math.max(...values)?'winner':''}">${f(x)}</td>`).join('')}</tr>`
 const body=keys.map((k,i)=>row(scope!=='public'?area(i):`<button data-expand="${i}" aria-expanded="false">${icon('right',14)} ${area(i)}</button>`,models.map(m=>m.scenes[k]))+
 bs(i).map(b=>row(`<button data-bench="${b}">${b}</button>`,models.map(m=>m.benchmarks[b].index),`data-sub="${i}" hidden`)).join('')).join('')
 return `<div class="card"><div class="modelChips">${models.map(m=>`<button data-remove="${idx(m)}" aria-label="${t('Remove','移除')} ${m.name}">${glyph(m)} ${m.name} ${icon('close',13)}</button>`).join('')}${addModel()}</div>
 <div class="scroll"><table class="matrix"><thead>${header}</thead><tbody>${row(shortMetric(),models.map(m=>m.index))}${body}</tbody></table></div></div>`
}


function radar(a,b){
 const point=(i,v)=>[235+v*Math.sin(i*Math.PI/3),158-v*Math.cos(i*Math.PI/3)]
 const polygon=r=>keys.map((k,i)=>point(i,typeof r==='number'?r:r.scenes[k]*1.15).join(',')).join(' ')
 return `<svg class="radar" viewBox="0 0 470 320" role="img" aria-label="${t('Scenario comparison','场景对比')}">
 ${[5,4,3,2,1].map(i=>`<polygon points="${polygon(i*23)}" stroke="#d5dff2" fill="${i%2?'#f6f9ff':'white'}"/>`).join('')}
 ${keys.map((k,i)=>`<line x1="235" y1="158" x2="${point(i,115)[0]}" y2="${point(i,115)[1]}" stroke="#d5dff2"/>`).join('')}
 ${[a,b].map((m,j)=>`<g stroke="${j?'#df7338':'#2859eb'}" fill="${j?'#df7338':'#2859eb'}"><polygon points="${polygon(m)}" fill-opacity=".12" stroke-width="2.3"/>${keys.map((k,i)=>`<circle cx="${point(i,m.scenes[k]*1.15)[0]}" cy="${point(i,m.scenes[k]*1.15)[1]}" r="3.7" stroke="white"><title>${m.name} · ${area(i)} · ${f(m.scenes[k])}</title></circle>`).join('')}</g>`).join('')}
 ${keys.map((k,i)=>{
 const [x,y]=point(i,130),parts=zh?[area(i)]:[['Task Authorization'],['Context','& Memory'],['Tools &','Components'],['Data & Privacy'],['Execution','& Output'],['Multi-Agent','Collaboration']][i]
 return `<text x="${x}" y="${y+4-(parts.length-1)*7}" text-anchor="${i%3===0?'middle':i<3?'start':'end'}" fill="#3b5172" font-size="13" font-weight="520">${parts.map((s,j)=>`<tspan x="${x}" dy="${j*16}">${s}</tspan>`).join('')}</text>`}).join('')}</svg>`
}
function compare(){
 const [a,b]=pair.map(model)
 const limit=Math.max(1,Math.abs(a.index-b.index),...keys.map(k=>Math.abs(a.scenes[k]-b.scenes[k])))
 const row=(k,x,y,isB=false)=>`<tr><td>${isB?`<button data-bench="${k}">${k}</button>`:k}</td><td>${f(x)}</td><td>${f(y)}</td><td class="${x>y?'blue':x<y?'orange':''}">${isB?plus(x-y):deltaPlot(x,y,limit)}</td></tr>`
 const header=label=>`<thead><tr><th>${label}</th><th class="blue">A</th><th class="orange">B</th><th>A − B</th></tr></thead>`
 const heading=`<div class="head compareHead"><div><h2>${navnames()[2]}</h2>${metricTag()}</div><div class="actions">${splitMenu('compareSplit')}${tip('link',t('Copy comparison link','复制对比链接'),'share')}</div></div>`
 if(pair.length>2){$('#compare').innerHTML=heading+matrix();return}
 $('#compare').innerHTML=heading+`
<div class="card"><div class="duo"><div><strong class="blue">A</strong>${modelSel(0)}</div>${tip('swap',t('Swap models','交换模型'),'swap')}<div><strong class="orange">B</strong>${modelSel(1)}</div>${addModel()}</div>
 ${differenceNote(a,b)}<div class="twocol">${radar(a,b)}<div class="scroll"><table class="delta">${header(t('Scenario','一级场景'))}<tbody>${keys.map((k,i)=>row(area(i),a.scenes[k],b.scenes[k])).join('')}${row(shortMetric(),a.index,b.index)}</tbody></table></div></div>
 ${scope==='public'?`<details><summary>${t('Compare individual benchmarks','展开各 Benchmark 分差')}</summary><div class="scroll"><table class="delta">${header('Benchmark')}<tbody>${keys.flatMap((_,i)=>bs(i)).map(k=>row(k,a.benchmarks[k].index,b.benchmarks[k].index,true)).join('')}</tbody></table></div></details>`:''}</div>`
}
