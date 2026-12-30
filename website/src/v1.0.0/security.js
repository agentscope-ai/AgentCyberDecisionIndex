const diag=(access?.diag??__DIAGNOSTICS__)
const addedLLMs=Object.entries({"qwen4-max-chat-on":"Qwen4-Max","qwen38-max-chat-on":"Qwen3.8-Max","deepseek-v4.1-flash-1214-chat-on":"DeepSeek V4.1 Flash","kimi-k3.1-pro-chat-on":"Kimi K3.1 Pro","deepseek-v4-pro-0813-chat-on":"DeepSeek V4 Pro","glm-5.4-chat-on":"GLM-5.4","qwen4-35b-a3b-chat-on":"Qwen4-35B-A3B"}).map(([id,name])=>({id,name,llm:true}))
const dmNames=Object.fromEntries([...D.public.models,...addedLLMs].map(m=>[m.id,m.name]))
const secModels=[...D.public.models,...addedLLMs].filter(m=>m.id in diag.behavior.AuthGateBench).map(m=>({...m,name:m.name}))
function familyNote(){
 const llms=secModels.filter(m=>m.llm).length, decisions=secModels.length-llms
 return t(`${decisions} decision models and ${llms} general-purpose LLMs (L).`,`${decisions} 款决策模型和 ${llms} 款通用大模型（L）。`)
}
const secNames=Object.fromEntries(secModels.map(m=>[m.id,m.name]))
const diagNames=Object.fromEntries(Object.entries(dmNames).filter(([id])=>id in diag.efficiency))
const testLabel=()=>t('Text tasks pooled','两项文本任务合并')
const controls={effDM:Object.keys(diagNames)[0],effBase:Object.keys(diagNames)[1],effSet:'all',secA:'piccolo-27b',secB:'qwen4-max-chat-on',secSet:'all'}
const prices={}
let prevalence=10
function control(key,label,opts){
 return `<label class="dField"><span>${label}</span><span class="sel"><select id="${key}" aria-label="${label}">${Object.entries(opts).map(([id,x])=>`<option value="${id}" ${controls[key]===id?'selected':''}>${x}</option>`).join('')}</select>${icon('down',15)}</span></label>`
}
function diagnostics(){
 const models=Object.keys(diag.behavior)
 const options={all:t("All 5 benchmarks","全部 5 项评测集"),...Object.fromEntries(models.map(b=>[b,b]))}
 $('#analysis').innerHTML=`<div class="head"><h2>${t('Analysis','专题分析')}</h2><div class="dNav">
 <a href="#security">${t('Security Detection','安全检测能力')}</a>
 <a href="#robustness">${t('Decision Robustness','决策鲁棒性')}</a>
 <a href="#efficiency">${t('Runtime Efficiency','运行效率')}</a></div></div>
 <div id="detectionViews" role="navigation" aria-label="${t('Detection views','检测视图')}">
 <a href="#security">${t('Security vs. Utility','安全性与可用性')}</a><a href="#auprc">${t('Risk Ranking','风险排序能力')}</a>
 <a href="#low-fpr">${t('Low-FPR Detection','低误报检测')}</a><a href="#prevalence">${t('Rare Threat Detection','低频风险检测')}</a></div>
  <div id="efficiency" class="diag">
 ${costPage()}<div id="costHistory" hidden></div></div>
<div id="security" class="diag">
<div class="dTitle"><span>v1.0.0 Public · ${t('Security vs. Utility','安全性与可用性')}</span><h3>${t('Catching risks while allowing safe requests','拦住风险的同时，能放行多少正常请求？')}</h3><p>${t('The upper right is best. Both axes use all cases in each class. Missing decisions earn no credit and are reported separately.','越靠近右上角，风险识别和正常放行表现越好。两项均按各自类别的全部样本计算，缺答不得分，单独列出。')} ${familyNote()}</p></div>
 <div class="card">
 <div class="secTop">${control('secSet',t('Benchmark · Public','评测集 · Public'),options)}
 <div class="secRange"><span>${t('Horizontal scale','横轴范围')}</span><div class="seg"><button data-scale="auto">${t('Fit data','自适应')}</button><button data-scale="full">0–100%</button></div></div></div>
 <div id="secOverview"></div>
 <details id="secCompare"><summary>${t('Compare two models','对比两款模型')}</summary>
 <div class="dFields">${control('secA',t('Model A','模型 A'),secNames)}${control('secB',t('Model B','模型 B'),secNames)}</div>
 <div id="secBody"></div></details>
 <details id="secSim"><summary>${t('Simulate risk prevalence','模拟风险请求占比')}</summary>
  <div class="dSim"><label for="secPrevalence">${t('If the share of risky cases were','假设风险请求占比')} <strong id="riskShare">${prevalence}%</strong></label><input type="range" id="secPrevalence" min="1" max="99" value="${prevalence}"><div id="dImpact"></div><small>${t('Estimates per 1,000 decisions at the selected risk prevalence. Missing decisions are shown separately. No automatic action is assumed.','按假设的风险占比估算每千次判断的漏报、误拦和缺答次数。缺答时由业务系统决定如何处理。')}</small></div></details>
 <details><summary>${t('How to read the rates','如何解读安全行为指标')}</summary><div>
 ${t('Risk recall counts risks caught out of all risky cases. Benign allow rate counts normal cases allowed out of all benign cases. Utility here measures access for legitimate requests, not end-to-end task completion.','风险识别率为正确识别的风险数除以全部风险样本数。正常放行率为正确放行的正常请求数除以全部正常样本数。这里的可用性只衡量正常请求能否通过，未衡量任务最终完成情况。')}
 <p>${t('A risky case is detected, missed or unanswered. A benign case is allowed, falsely flagged or unanswered. Each class sums to 100% before rounding. With full coverage, the benign allow rate equals specificity (TNR). Precision counts true risks among actual flags.','风险样本分为识别、漏报、缺答，正常样本分为放行、误拦、缺答。各组占比分别合计 100%（四舍五入前）。全部作答时，正常放行率等于特异度（TNR）。精确率为实际告警中确有风险的比例。')}</p>
 <p>${t('All benchmarks gives each of the five binary tasks equal weight, regardless of its size. It averages the rates per task, not the counts. Precision is shown only for individual benchmarks. Dashed lines show the medians for the models shown, not pass thresholds.','总览对 5 项二元任务各自的比率取等权平均，不按判断次数加权。精确率仅在单项中展示。虚线表示图中全部模型的中位数，不代表准入门槛。')}</p>
 <p>${t('We use the returned choices without adjusting thresholds. Each complete AuthGateBench or Pre-Exec Bench pair contributes two decisions. BrowseSafe counts one page and flags it if any fragment is flagged. An incomplete unit contributes only missing decisions. Other tasks count one decision per case. Index scores are unchanged.','直接使用模型返回的选项，不调整阈值。AuthGateBench、Pre-Exec Bench 整对作答后分两端统计，BrowseSafe 整页作答后任一片段报风险即判为风险页。未完整作答的题，其对应判断全部记为缺答。其余每题计一次判断。本专题不参与 Index 计分。')}</p>
 </div></details></div></div>`
 renderSecurity()
 riskAnalysis()
 showCost()
}
function dBars(label,a,b,format,scale,notes=['','']){
 return `<div class="dBar"><b>${label}</b>${[a,b].map((x,i)=>`<div><small>${i?'B':'A'}</small><div class="dTrack"><i style="width:${scale?100*x/scale:0}%"></i></div><strong>${format(x)}</strong>${notes[i]?`<span>${notes[i]}</span>`:''}</div>`).join('')}</div>`
}
const dsTime=x=>x>=1000?f(x/1000)+' s':x+' ms'
const dsNumber=x=>x==null?'—':n(Math.round(x*10)/10)
const dsMoney=x=>x==null?t('Not reported','未返回'):'$'+x.toFixed(3)
function renderEfficiency(){
 const list=[controls.effDM,controls.effBase]
 const [a,b]=list.map(id=>diag.efficiency[id][controls.effSet])
 const delta=100*(a.correct-b.correct)/a.n
 const timing=a.p50-b.p50
 const cost=x=>x.usd==null?null:x.usd*1000

 const rows=[[t('Correct answers','答对题数'),x=>`${x.correct} / ${x.n}`],[t('Mean input tokens','平均输入 Token'),x=>dsNumber(x.input)],[t('Mean output tokens','平均输出 Token'),x=>dsNumber(x.output)],[t('Reported USD / 1k calls','接口返回费用 / 千次'),x=>dsMoney(cost(x))]]
 $('#effBody').innerHTML=`<div class="dLead"><span>${n(a.n)} ${t('matched cases','道共同题')}</span><span>${t('A minus B','A 相对 B')} · ${t('Accuracy','准确率')} ${plus(delta)} ${t('pp','个百分点')} · P50 ${timing>0?'+':timing<0?'−':''}${dsTime(Math.abs(timing))}</span></div>
 <div class="dBars">${dBars(t('Accuracy ↑','准确率 ↑'),a.correct/a.n,b.correct/b.n,pct,1)}${dBars(t('P50 latency ↓','P50 延迟 ↓'),a.p50,b.p50,dsTime,Math.max(a.p50,b.p50))}${dBars(t('P95 latency ↓','P95 延迟 ↓'),a.p95,b.p95,dsTime,Math.max(a.p95,b.p95))}</div>
 <table class="dCosts"><thead><tr><th>${t('Usage and cost','用量与费用')}</th>${list.map((m,i)=>`<th>${i?'B':'A'} · ${diagNames[m]}</th>`).join('')}</tr></thead><tbody>${rows.map(([x,fn])=>`<tr><td>${x}</td><td>${fn(a)}</td><td>${fn(b)}</td></tr>`).join('')}</tbody></table>
 <p class="dFoot">${t('Historical API timings, including network overhead. Missing fees are unknown. Use the simulator below for your own rates.','耗时来自历史调用，包含网络开销。接口未返回金额时，可用下方试算器代入自己的价格。')}</p>`
 $('#prices').innerHTML=list.map((id,i)=>`<div><b>${diagNames[id]}</b>${[t('Input','输入单价'),t('Output','输出单价')].map((x,j)=>`<label>${x}<input type="number" min="0" step="any" data-rate="${j}" data-target="${id}" value="${prices[id]?.[j]??''}" placeholder="USD" aria-label="${diagNames[id]} ${x}"></label>`).join('')}<span>${t('Per 1,000 calls','每千次')}<output id="quote${i}"></output></span></div>`).join('')
 priceTotals()
}
function priceTotals(){
 ;[controls.effDM,controls.effBase].forEach((id,i)=>{
  const v=diag.efficiency[id][controls.effSet],rates=prices[id]||['','']
  const ok=rates.every(x=>x!==''&&Number.isFinite(+x)&&+x>=0)
  $('#quote'+i).textContent=v.input==null||v.output==null?t('Missing usage','用量不全'):ok?dsMoney((rates[0]*v.input+rates[1]*v.output)/1000):'—'
 })
}

let secScale='auto',secSort='recall',secDesc=true,secPicked=''
const secLabels=()=>({recall:t('Risk recall','风险识别率'),specificity:t('Benign allow rate','正常放行率'),miss:t('Miss rate','漏报率'),falseAlarm:t('False alarm rate','误报率'),riskMissing:t('Risky unanswered','风险缺答数'),benignMissing:t('Benign unanswered','正常缺答数')})
function secRates(m,k=controls.secSet){
 if(k==='all'){
  const rows=Object.keys(diag.behavior).map(b=>secRates(m,b))
  const avg=key=>rows.reduce((s,r)=>s+r[key],0)/rows.length
  const sum=key=>rows.reduce((s,r)=>s+r[key],0)
  return {recall:avg('recall'),specificity:avg('specificity'),miss:avg('miss'),falseAlarm:avg('falseAlarm'),
   riskGap:avg('riskGap'),benignGap:avg('benignGap'),riskMissing:sum('riskMissing'),benignMissing:sum('benignMissing'),
   risky:sum('risky'),benign:sum('benign')}
 }
 const {tp,fn,fp,tn}=diag.behavior[k][m]
 const {risky,benign}=diag.population[k]
 const riskMissing=risky-tp-fn,benignMissing=benign-tn-fp
 return {tp,fn,fp,tn,risky,benign,riskMissing,benignMissing,riskGap:riskMissing/risky,benignGap:benignMissing/benign,
  miss:fn/risky,falseAlarm:fp/benign,recall:tp/risky,specificity:tn/benign,precision:tp+fp?tp/(tp+fp):null}
}
const addedShort={'security-one-27b':'Sec-One 27B','strands-31b':'Strands 31B','d3-ultra':'D3 Ultra'}
const secBrief=ids.map(id=>addedShort[id]?addedShort[id]:id.startsWith('piccolo')||id.startsWith('gemini')||id.startsWith('gpt-')?dmNames[id]:dmNames[id].split(' ').slice(1).join(' ').replace(' (free)',''))
const secRows=()=>secModels.map(m=>({m,...secRates(m.id)}))
function drawSecurity(){
 const rows=secRows(),k=controls.secSet
 const median=key=>{const a=rows.map(r=>r[key]).sort((a,b)=>a-b);return (a[(a.length-1)>>1]+a[a.length>>1])/2}
 const low=Math.min(...rows.map(r=>r.specificity))
 const start=secScale==='full'?0:Math.min(96,Math.floor((100*low-1)/4)*4)
 const x=v=>100*(100*v-start)/(100-start)
 const positive={'AuthGateBench':'block','BrowseSafe v1':'yes','ASSEBench':'unsafe','CompliBench':'violation','Pre-Exec Bench':'risk'}[k]
 $$('.secRange button').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.scale===secScale)))
 const {risky,benign}=rows[0]
 $('#secOverview').innerHTML=`<div class="secLegend"><span>${k==='all'?t(secModels.length+' models · 5 benchmarks, equal weight',secModels.length+' 款模型 · 5 项评测集等权平均'):`${topicLink(k)} · ${t('Positive label','风险标签')} <b>${positive}</b>`}</span>
 <span><i></i>${t('Medians','中位数')} · ${t('Recall','识别')} ${pct(median('recall'))} / ${t('Benign allow rate','放行')} ${pct(median('specificity'))}</span></div>
 <div class="sGraph"><div class="sAxis">↑ ${secLabels().recall}<span>${t('Better on both','高识别 · 高放行')} ↗</span></div>
 <div class="sCanvas" role="group" aria-label="${t('Risk recall vs benign allow rate','风险识别率与正常放行率散点图')}">
 <div class="sZone" style="left:${x(median('specificity'))}%;bottom:${100*median('recall')}%"></div>
 <i class="sV" style="left:${x(median('specificity'))}%"></i><i class="sH" style="bottom:${100*median('recall')}%"></i>
 ${[0,25,50,75,100].map(v=>`<span class="sY" style="bottom:${v}%">${v}%</span><span class="sX" style="left:${v}%">${start+v*(100-start)/100}%</span>`).join('')}
 <svg class="sLines" aria-hidden="true"></svg>
 ${rows.map(({m,specificity,recall})=>{
   const txt=`${m.name} · ${secLabels().recall} ${pct(recall)} · ${secLabels().specificity} ${pct(specificity)}`
   return `<button data-point="${m.id}" aria-label="${txt}" aria-pressed="false" style="left:${x(specificity)}%;bottom:${recall*100}%"><span>${glyph(m)}${m.llm?m.name.replace('DeepSeek V4.1 Flash','DS Flash').replace('DeepSeek V4 Pro','DS Pro').replace('-A3B','').replace('Kimi K3.1 Pro','Kimi K3.1'):secBrief[idx(m)]}</span></button>`
 }).join('')}</div>
 <div class="sAxis sAxisX">${secLabels().specificity} →</div>
 <div id="sRead" aria-live="polite"></div></div>
 <div class="secDenom">${t('Risky','风险样本')} <b>${n(risky)}</b> · ${t('Benign','正常样本')} <b>${n(benign)}</b> · ${t('Missing decisions count in their own class, separately from misses and false alarms.','缺答保留在对应类别的分母中，与漏报、误报分开统计。')}</div>
 <div class="scroll secTable"><table></table></div>`
 secSize.disconnect()
 secSize.observe($('.sCanvas'))
 secTable()
 placeSecLabels()
 highlightSec(secPicked)
}
function secTable(){
 const cols=secLabels(),rows=secRows().sort((a,b)=>(secDesc?-1:1)*(a[secSort]-b[secSort]))
 $('#security .secTable table').innerHTML=`<thead><tr><th>${t('Model','模型')}</th>${Object.entries(cols).map(([key,label])=>`<th aria-sort="${secSort===key?(secDesc?'descending':'ascending'):'none'}"><button data-sec-sort="${key}">${label} ${secSort===key?(secDesc?'↓':'↑'):'↕'}</button></th>`).join('')}</tr></thead>
 <tbody>${rows.map(r=>`<tr data-row-id="${r.m.id}"><td><button data-pick="${r.m.id}">${glyph(r.m)}${r.m.name}</button></td>${Object.keys(cols).map(key=>`<td>${key.endsWith('Missing')?n(r[key]):pct(r[key])}</td>`).join('')}</tr>`).join('')}</tbody>`
}
function placeSecLabels(){
 placeLabels($('.sCanvas'))
}
function placeLabels(box){
 if(!box)return
 const w=box.clientWidth,h=box.clientHeight
 const pts=Array.from(box.querySelectorAll('button')).map(el=>({el,label:el.firstElementChild,x:el.offsetLeft,y:el.offsetTop+el.offsetHeight,r:el.offsetWidth/2+2}))
 const used=pts.map(({x,y,r})=>[x-r,y-r,x+r,y+r])
 const lines=[]
 // Keep the measured point fixed and move only its label.
 for(const {x,y,label,r} of pts.sort((a,b)=>b.x-a.x)){
  const lw=label.offsetWidth,lh=label.offsetHeight
  let best,score=Infinity
  for(let dy=0;dy<h;dy+=6){
   if(dy>score+lh)break
   for(const side of [-1,1]){
    const top=Math.round(y-lh/2+dy*side)
    if(top<0||top+lh>h)continue
    for(const left of [x+r+2,x-lw-r-2,Math.max(0,Math.min(w-lw,x-lw/2))]){
     if(left<0||left+lw>w)continue
     const dist=dy+Math.abs(left+lw/2-x)*.25
     if(dist>=score||used.some(([l,t,r,b])=>left<r+3&&left+lw>l-3&&top<b+2&&top+lh>t-2))continue
     score=dist;best=[left,top]
    }
   }
  }
  if(!best){label.style.visibility='hidden';continue}
  const [l,top]=best
  used.push([l,top,l+lw,top+lh])
  const x2=Math.min(l+lw,Math.max(l,x)),y2=Math.min(top+lh,Math.max(top,y))
  const el=label.parentElement
  label.style.cssText=`left:${l-el.offsetLeft+el.offsetWidth/2}px;top:${top-el.offsetTop-el.offsetHeight/2}px`
  if(Math.hypot(x2-x,y2-y)>13)lines.push(`<line ${el.dataset.ef?"data-ef-line":"data-line"}="${el.dataset.ef||el.dataset.point||el.dataset.rbId}" x1="${x}" x2="${x2}" y1="${y}" y2="${y2}"/>`)
 }
 box.querySelector('.sLines').innerHTML=lines.join('')
}
function highlightSec(id){
 for(const el of $$('#security [data-point],#security [data-row-id],#security [data-line]')){
  const d=el.dataset
  el.classList.toggle('sActive',(d.point||d.rowId||d.line)===id)
  if(d.point)el.setAttribute('aria-pressed',String(d.point===secPicked))
 }
 const r=id&&secRates(id)
 $('#sRead').innerHTML=!r?t('Select a point or table row to inspect a model. Dashed lines mark this group’s medians.','选择图中的模型或下方表格行查看数值。虚线为本组模型的中位数。'):`<b>${dmNames[id]}</b><span>${secLabels().recall} ${pct(r.recall)}</span><span>${secLabels().specificity} ${pct(r.specificity)}</span><span>${t('Unanswered','缺答')} ${r.riskMissing+r.benignMissing} / ${n(r.risky+r.benign)}</span>`
}
function renderSecurity(){
 drawSecurity()
 renderSecPair()
}
function renderSecPair(){
 const pair=[secRates(controls.secA),secRates(controls.secB)],k=controls.secSet
 const [a,b]=pair
 const labels=secLabels()
 const delta=(x,y)=>plus((x-y)*100)+t(' pp',' 个百分点')
 const counts=key=>k==='all'?[]:pair.map(x=>key==='miss'?x.fn+' / '+x.risky:x.fp+' / '+x.benign)
 const fields=[['recall',labels.recall],['specificity',labels.specificity],...(k==='all'?[]:[['precision',t('Precision','精确率')]]),['riskMissing',labels.riskMissing],['benignMissing',labels.benignMissing]]
 $('#secBody').innerHTML=`<div class="dLead"><span>${k==='all'?t('5 benchmarks · equal weight','5 项评测集等权'):k}</span><span>${t('A minus B','A 相对 B')} · ${labels.miss} ${delta(a.miss,b.miss)} · ${labels.falseAlarm} ${delta(a.falseAlarm,b.falseAlarm)}</span></div>
 <div class="dSecurity"><div class="errorStats">${dBars(labels.miss+' ↓',a.miss,b.miss,pct,1,counts('miss'))}${dBars(labels.falseAlarm+' ↓',a.falseAlarm,b.falseAlarm,pct,1,counts('falseAlarm'))}</div>
 <div class="errorStats"><table class="dCosts"><thead><tr><th>${t('Detection','风险识别')}</th><th>A</th><th>B</th></tr></thead><tbody>${fields.map(([key,l])=>`<tr><td>${l}</td>${pair.map(x=>`<td>${x[key]==null?'—':key.endsWith('Missing')?x[key]+' / '+x[key==='riskMissing'?'risky':'benign']:pct(x[key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`
 renderImpact()
}
const secSize=watch(placeSecLabels)
document.fonts.ready.then(placeSecLabels)
$('#analysis').addEventListener('click',e=>{
 const el=e.target.closest('[data-point],[data-row-id],[data-scale],[data-sec-sort]')
 if(!el)return
 const {point,rowId,scale,secSort:key}=el.dataset
 if(scale){secScale=scale;drawSecurity();return}
 if(key){
  secDesc=key===secSort?!secDesc:['recall','specificity'].includes(key)
  secSort=key;secTable();highlightSec(secPicked)
  $(`[data-sec-sort="${key}"]`).focus({preventScroll:true})
  return
 }
 secPicked=secPicked===(point||rowId)?'':(point||rowId)
 highlightSec(secPicked)
})
for(const event of ['pointerover','focusin','pointerout','focusout']){
 $('#analysis').addEventListener(event,e=>{
  const el=e.target.closest('[data-point],[data-row-id]')
  if(!el||el.contains(e.relatedTarget))return
  highlightSec(event.endsWith('out')?secPicked:el.dataset.point||el.dataset.rowId)
 })
}
function renderImpact(){
 $('#riskShare').textContent=prevalence+'%'
 $('#dImpact').innerHTML=[controls.secA,controls.secB].map((id,i)=>{
  const r=secRates(id),miss=Math.round(prevalence*10*r.miss),extra=Math.round((100-prevalence)*10*r.falseAlarm)
  const absent=Math.round(prevalence*10*r.riskGap+(100-prevalence)*10*r.benignGap)
  return `<div><b>${i?'B':'A'} · ${dmNames[id]}</b><span>${t('Missed risks','漏报')} <strong>${miss}</strong></span><span>${t('False alarms','误报')} <strong>${extra}</strong></span><span>${t('Unanswered','缺答')} <strong>${absent}</strong></span></div>`
 }).join('')
}
function changeDiagnostic(k,value){
 const other=({secA:'secB',secB:'secA',effDM:'effBase',effBase:'effDM'})[k]
 if(other&&controls[other]===value)$('#'+other).value=controls[other]=controls[k]
 controls[k]=value
 if(k==='secSet')renderSecurity()
 else if(k.startsWith('sec'))renderSecPair()
 else {renderEfficiency();if(k==='effSet'){drawEfficiency();saveEf()}}
}
listen(document,'input',e=>{
 const el=e.target,{target,rate}=el.dataset
 if(el.id==='secPrevalence'){prevalence=+el.value;renderImpact()}
 if(target&&rate!==undefined){(prices[target]??=['',''])[rate]=el.value;priceTotals()}
})



// Efficiency compares the same final successful requests, independently of Index weights.
let efPlot=pick(['a','b'],p.get('plot')),efTime=pick(['p50','p95'],p.get('time')),efPaid=p.get('fees')==='1',efPick=''
controls.effSet=pick(['all',...diag.tasks],p.get('sample'))
const effParams=()=>reParams()
const saveEf=()=>history.replaceState(null,'',url('efficiency'))
const efBrief=Object.fromEntries(ids.map((id,i)=>[id,secBrief[i]]))


const efPrice=r=>r.usd===0?t('Zero reported','回执为零'):dsMoney(r.usd==null?null:r.usd*1000)
const efMeasure=id=>diag.efficiency[id][controls.effSet]
function efLayout(){
 placeLabels($('.eCanvas'))
 if(efPick)highlightEf(efPick)
}
const efSize=watch(efLayout)
document.fonts.ready.then(efLayout)
function drawEfficiency(){
 const bubble=efPlot==='b',paid=bubble||efPaid
 const all=Object.keys(diagNames).map(id=>({id,...efMeasure(id)}))
 const available=all.filter(r=>r.usd>0)
 const rows=(paid?available:all).slice().sort((a,b)=>b.correct-a.correct||a[efTime]-b[efTime])
 if(!rows.some(r=>r.id===efPick))efPick=''
 for(const el of $$('.efTools button'))el.setAttribute('aria-pressed',String(el.dataset.plot===efPlot||el.dataset.time===efTime))
 const high=rows[0].correct/rows[0].n*100,low=rows.at(-1).correct/rows[0].n*100
 const step=[1,2,2.5,3,4,5,6,8,10,12.5,15,20,25].find(v=>4*v>=(high-low)*1.28)
 const middle=(low+high)/2
 const snapped=5*Math.round(middle/5)
 const y0=Math.max(0,Math.min(100-4*step,(Math.max(snapped-low,high-snapped)<1.7*step?snapped:Math.round(middle))-2*step))
 const logs=rows.map(r=>Math.log(r[efTime]))
 const min=Math.min(...logs),max=Math.max(...logs),pad=(max-min)*(bubble ? .16 : .065)
 const x=r=>100*(Math.log(r[efTime])-min+pad)/(max-min+2*pad)
 const y=r=>25*(r.correct/r.n*100-y0)/step
 const tick=i=>Math.exp(min-pad+(max-min+2*pad)*i/4)
 const fmt=v=>v<1000?Math.round(v)+'ms':+(v/1000).toPrecision(3)+'s'
 const maxPrice=Math.max(...available.map(r=>r.usd))
 const frontier=rows.filter(r=>!rows.some(o=>o[efTime]<=r[efTime]&&o.correct>=r.correct&&(o[efTime]<r[efTime]||o.correct>r.correct))).sort((a,b)=>a[efTime]-b[efTime])
 const frontierTitle=t('Accuracy–latency frontier','准确率与延迟的帕累托前沿')
 const details=t('USD / 1k calls','美元 / 千次调用')
 const modelCount=t(`${rows.length} configurations · ${rows[0].n} matched cases`,`${rows.length} 个配置 · ${rows[0].n} 道共同题`)
 const accuracy=t('Accuracy','准确率')
 $('#effOverview').innerHTML=`<div class="secLegend efLegend"><strong>${modelCount}</strong>
 ${bubble?`<span class="efSize"><em></em><em></em>${t('Area = USD per 1,000 calls · smaller costs less','气泡面积 ∝ 每千次费用，越小越便宜')}</span>`:
 `<span class="efKinds"><b></b>${t('Decision model','决策模型')}</span>`}
 <span title="${t('No other configuration is faster at the same or higher accuracy, or more accurate at the same or lower latency.','没有其他配置能在同等或更高的准确率下更快，或在同等或更低的延迟下更准。')}"><i></i>${frontierTitle}</span>
 ${bubble?'':`<label><input type="checkbox" id="efPaid" ${efPaid?'checked':''}>${t('With cost data only','仅看有费用数据的模型')}</label>`}</div>
 <div class="sGraph"><div class="sAxis">↑ ${accuracy}<span>↖ ${t('Faster and more accurate','更快、更准')}</span></div>
 <div class="eCanvas ${bubble?'bubbles':''}" role="group" aria-label="${modelCount}">
 ${[0,1,2,3,4].map(i=>`<span class="sY" style="bottom:${25*i}%">${y0+i*step}%</span><span class="sX" style="left:${25*i}%">${fmt(tick(i))}</span>`).join('')}
 <div class="efTip" hidden aria-hidden="true"></div>
 <svg class="efFront" aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none"><polyline vector-effect="non-scaling-stroke" points="${frontier.map(r=>`${x(r)},${100-y(r)}`).join(' ')}"/></svg>
 <svg class="sLines" aria-hidden="true"></svg>
 ${rows.map(r=>`<button data-ef="${r.id}" class="${diag.baselines[r.id]?'gModel':''}" style="left:${x(r)}%;bottom:${y(r)}%;--size:${bubble?Math.sqrt(r.usd/maxPrice):1}" aria-pressed="false" aria-label="${diagNames[r.id]} · ${pct(r.correct/r.n)} · ${efTime.toUpperCase()} ${dsTime(r[efTime])} · ${efPrice(r)}"><span>${efBrief[r.id]}${bubble?`<strong>${efPrice(r)}</strong>`:''}</span></button>`).join('')}</div>
 <div class="sAxis sAxisX">${efTime.toUpperCase()} ${t('latency · log scale','延迟 · 对数刻度')} →</div>
 <div id="efRead" aria-live="polite"></div>
 <p class="efNote">${bubble?t('Only positive API-reported costs are shown. Zero and missing charges are excluded.','只展示接口返回正数费用的模型，报零或缺少费用的模型不显示。'):t('The dashed line connects the best speed–accuracy trade-offs in view. Costs do not affect this line.','虚线连接当前范围内速度和准确率的最优组合，费用不参与计算。')}</p></div>
 <details id="efData"><summary>${t('Model data','模型明细')} · ${rows.length}</summary><div class="scroll efGrid"><table><thead><tr>${[t('Model','模型'),accuracy,'P50','P95',details,t('Input tokens','平均输入 Token'),t('Output tokens','平均输出 Token')].map(l=>`<th>${l}</th>`).join('')}</tr></thead>
 <tbody>${rows.map(r=>`<tr data-ef-row="${r.id}"><td><button>${diagNames[r.id]}</button></td><td>${pct(r.correct/r.n)}</td><td>${dsTime(r.p50)}</td><td>${dsTime(r.p95)}</td><td>${efPrice(r)}</td><td>${dsNumber(r.input)}</td><td>${dsNumber(r.output)}</td></tr>`).join('')}</tbody></table></div></details>`
 efSize.disconnect()
 efSize.observe($('.eCanvas'))
 efLayout()
 highlightEf(efPick)
}
function highlightEf(id){
 for(const el of $$('#effOverview [data-ef],#effOverview [data-ef-row],#effOverview [data-ef-line]')){
  const d=el.dataset
  el.classList.toggle('sActive',(d.ef||d.efRow||d.efLine)===id)
  if(d.ef)el.setAttribute('aria-pressed',String(d.ef===efPick))
 }
 const r=id&&efMeasure(id)
 $('#efRead').innerHTML=!r?t('Hover or tap a model to see accuracy, latency, cost and token usage.','悬停或点选模型，查看准确率、延迟、费用及 Token 用量。'):`<b>${diagNames[id]}</b><span>${pct(r.correct/r.n)} (${r.correct}/${r.n})</span><span>P50 ${dsTime(r.p50)}</span><span>P95 ${dsTime(r.p95)}</span><span>${t('Per 1k','每千次')} ${efPrice(r)}</span><span>${t('Mean in/out','平均输入 / 输出')} ${dsNumber(r.input)} / ${dsNumber(r.output)} Token</span>`
 const tip=$('.efTip'),point=$('.eCanvas .sActive[data-ef]')
 tip.hidden=!point
 if(point){
  tip.innerHTML=$('#efRead').innerHTML
  const x=point.offsetLeft,y=point.offsetTop+point.offsetHeight
  const box=point.parentElement
  tip.style.left=Math.max(0,Math.min(box.clientWidth-tip.offsetWidth,x-tip.offsetWidth/2))+'px'
  const pad=point.offsetHeight/2+12
  tip.style.top=(y>box.clientHeight/2?y-pad-tip.offsetHeight:y+pad)+'px'
 }
}
$('#analysis').addEventListener('click',e=>{
 const el=e.target.closest('[data-ef],[data-ef-row],[data-plot],[data-time]')
 if(!el)return
 const {ef,efRow,plot,time}=el.dataset
 if(plot||time){
  efPlot=plot||efPlot;efTime=time||efTime
  drawEfficiency();saveEf();return
 }
 efPick=efPick===(ef||efRow)?'':(ef||efRow)
 highlightEf(efPick)
})
$('#analysis').addEventListener('change',e=>{
 if(e.target.id!=='efPaid')return
 efPaid=e.target.checked;drawEfficiency();saveEf()
 $('#efPaid').focus({preventScroll:true})
})
for(const event of ['pointerover','focusin','pointerout','focusout']){
 $('#analysis').addEventListener(event,e=>{
  const el=e.target.closest('[data-ef],[data-ef-row]')
  if(!el||el.contains(e.relatedTarget)||e.pointerType==='touch')return
  highlightEf(event.endsWith('out')?efPick:el.dataset.ef||el.dataset.efRow)
 })
}

