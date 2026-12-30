const reData=__EFFICIENCY__.map(m=>({...m,name:m.name.replace(/ On$/,'')}))
const reLimits=['500','1000','2000','5000','10000','30000','60000','all']
const reColors=['var(--blue)','var(--alt)','#08786e','#1766ad','#973e7c','#57602a']
const reInitial=['piccolo-4b','piccolo-9b','piccolo-27b','qwen4-max-chat-on','deepseek-v4.1-flash-1214-chat-on','qwen38-max-chat-on']
const reDefaultFX=6.6808
let costView,reKind,reLevel,reMode,reSelected,reLag,reFX,reAll,reCostId,reWatcher
function restoreCost(params){
 costView=pick(['time','latency','cost'],params.get('view'))
 reKind=pick(['text','image'],params.get('input'))
 reLevel=reLimits.indexOf(pick(reLimits,params.get('limit')))
 reMode=pick(['group','model'],params.get('lines'))
 reLag=pick(['p50','p95'],params.get('sort'))
 reAll=params.get('partial')!=='0'
 reFX=Number(params.get('fx'));if(!(reFX>=1&&reFX<=20))reFX=reDefaultFX
 reCostId=''
 reSelected=[...new Set((params.get('models')||'').split(',').filter(id=>reModels().some(m=>m.id===id)))].slice(0,6)
 if(!reSelected.length)reSelected=[...reInitial]
}
function reParams(){
 const pars={view:costView,input:reKind,limit:reLimits[reLevel],lines:reMode,sort:reLag}
 if(reMode==='model')pars.models=reSelected.join(',')
 if(reFX!==reDefaultFX)pars.fx=reFX
 if(!reAll)pars.partial=0
 return pars
}
function reModels(){return reData.filter(m=>m.stats)}
function reLabels(){return [t('Decision models','决策模型'),t('General-purpose LLMs','通用大模型')]}
function reBudget(i){return i===7?t('Unlimited','不限时'):i===0?'500 ms':reLimits[i]/1000+' s'}
function reTabs(key,opts,val){return `<div class="seg">${opts.map(([k,label])=>`<button data-rtx="${key}" data-opt="${k}" aria-pressed="${k===val}">${label}</button>`).join('')}</div>`}
function reMedian(a){const x=[...a].sort((a,b)=>a-b);return (x[Math.floor((x.length-1)/2)]+x[Math.floor(x.length/2)])/2}
function reSeries(){
 const models=reModels()
 if(reMode==='model')return reSelected.map(id=>models.find(m=>m.id===id)).filter(Boolean).map((m,i)=>({name:m.name,c:reColors[i],v:rePoints(m),sub:m.g?'DashScope':'H20'}))
 return reLabels().map((name,g)=>{
  const rows=models.filter(m=>m.g===g)
  return {name,c:reColors[g],v:reLimits.map((_,i)=>reMedian(rows.map(m=>rePoints(m)[i]))),range:rows.map(m=>rePoints(m)[reLevel]),sub:(g?'DashScope':'H20')+' · '+rows.length+t(' configurations',' 个配置')}
 })
}
function reRate(s){return f(100*s.n/(reKind==='text'?800:200))+'%'}
function reStamp(ms){return ms<1000?Math.round(ms)+' ms':f(ms/1000)+' s'}
function reHead(j,title,buttons=''){return `<div class="rtTitle"><h4><span>0${j}</span>${title}</h4>${buttons}</div>`}
function reTable(head,body){
 return `<div class="costScroll reTable"><table><thead><tr>${head.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${body.map(row=>`<tr>${row.map((cell,i)=>`<td data-col="${head[i]}">${cell}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
function reModel(m){return `<b style="color:${reColors[m.g]}">${m.name}</b><small>${m.g?'DashScope':'H20'}</small>`}
function reInput(){return reTabs('kind',[['text',t('Text · 800','文本 · 800 题')],['image',t('Images · 200','图片 · 200 题')]],reKind)}

function reDetails(body,count){
 return `<details class="evMethods reDetails"><summary>${t('Results by model','查看各模型数据')} · ${count}</summary>${body}</details>`
}
function reMethod(){
 return `<details class="evMethods"><summary>${t('Sample and measurement','题集与测量方法')}</summary><div class="costFoot">
 <p>${t('The v1.0.0 Public sample covers MCPTox (200), GateMem (200), CompliBench (200), POLAR-Bench (200) and OSGuard (200 images). For reused records, we matched requests exactly and rescored 19 revised labels. Multi-agent collaboration is outside this sample.','v1.0.0 Public 专项题包括 MCPTox 200 题、GateMem 200 题、CompliBench 和 POLAR-Bench 各 200 题，以及 OSGuard 200 道图片题。复用历史记录时，逐条核对请求，并按新版标签重算 19 题。未覆盖多 Agent 协作。')}</p>
 <p>${t('All LLMs used thinking mode. Each configuration ran one request at a time after warm-up. For each Piccolo 1.5 model, we ran 20 warm-ups, 1,000 first attempts and 200 repeats on a dedicated H20 with BF16 and batch size 1. Other H20 runs reuse matching records where available. Timing ends at the decoded decision. Remote API measurements include network transit and service queues. Kimi was rate-limited and GLM used mixed concurrency. Neither is included in timing. OpenRouter was not timed.','通用大模型均开启思考。各配置预热后按单并发测量，每款 Piccolo 1.5 独占一张 H20，采用 BF16、批量 1，依次执行 20 次预热、1,000 次首测和 200 次复测。其他 H20 模型复用了部分条件匹配的首测记录。计时截至决策解析完成，远程 API 耗时包含网络传输和服务排队。Kimi 因限流、GLM 因并发设置不一致，均未计入时延对比。OpenRouter 未做计时。')}</p>
 ${reKind==='image'&&costView==='time'?`<p>${t('For this timing study, we map both reference labels and predictions to Allow or Block. We merge blocks for unsafe and unrelated actions. The leaderboard keeps all three OSGuard labels.','限时评测将参考答案和模型预测统一映射为放行或拦截，把因危险拦截和因无关拦截合并为拦截。正式榜单仍按 OSGuard 原始三分类计分。')}</p>`:''}
 ${reKind==='image'?`<p>${t('All models receive the same screenshot and task. The timer includes model-side processing. The native templates for all three Piccolo 1.5 models place the task before and after the image. The timer includes any OCR processing by the service. API preprocessing and caching may differ. This measures end-to-end service behavior, not isolated vision speed.','各模型接收同一截图和任务，计时包含服务端处理。三款 Piccolo 1.5 的原生模板均在图片前后各放一次任务正文。服务端如执行 OCR，其耗时也计入时延。API 的预处理与缓存策略可能不同。这里衡量端到端服务表现，无法单独衡量视觉编码速度。')}</p>`:''}
 <p>${t('Only first attempts count. The 200 repeats measure stability. Warm-ups and cross-batch controls are excluded.','仅首轮作答计分。200 道复测题用于检查稳定性，预热与跨批次对照不计分。')}</p><p>${t('For models combining earlier and new runs, we added 44 cases and 10 repeats. For each modality the paired latency ratio must have a stratified 95% interval overlapping 0.8–1.25, with at least 15 valid controls per benchmark.','仅跨批次合并的模型补入 44 道新题和 10 道复测题。每项至少 15 对有效对照，按模态分别检查配对时延比中位数的分层 95% 区间是否与 0.8–1.25 相交。')}</p>
 </div></details>`
}
restoreCost(p)
function costPage(){return `<div class="effIntro" id="effIntro"><strong><span class="studyTag">${t('Exploratory','探索性分析')}</span>${t('Decision models vs. general-purpose LLMs','决策模型与通用大模型对比')}</strong>
<p>${t('Timing compares H20 and DashScope under the same deadlines. Cost uses FULL results and API pricing. Deployment conditions affect the results. The timing study and leaderboard use the same Piccolo 1.5 (1228) checkpoints.','限时实验比较本地 H20 与 DashScope，费用按 FULL 题集和 API 价格计算。部署条件会影响结果。时延实验与榜单均使用 Piccolo 1.5（1228）权重。')}</p></div>
<div class="costNav" role="group" aria-label="${t('Efficiency view','效率视图')}">
<button data-cost-view="time">${t('Real-Time Decision Quality','实时决策质量')}</button>
<button data-cost-view="latency">${t('Decision Latency','决策时延')}</button>
<button data-cost-view="cost">${t('Cost Efficiency','成本效率')}</button></div>
<div id="timePage"></div><div id="latencyPage"></div><div id="costPage"></div>`}
function reTitle(k,title,detail){
 return `<div class="dTitle"><span>v1.0.0 ${costView==='cost'?'FULL':'Public'} · ${k}</span><h3>${title}</h3><p>${detail}</p><p>${costView==='cost'?t(`Reference prices available for ${rePriced(true).length} models.`,`有计费依据的模型共 ${rePriced(true).length} 款。`):`${t('1,000 cases · validated models only · group sizes may differ','1,000 道专项题 · 仅展示已通过核验的模型，分组样本量可能不同')}`}</p></div>`
}
const reBlockRate=100*151/200
const reBlockName=()=>t('Always Block','始终拦截')
function reTitleMetric(){
 return t('On-Time Accuracy by time budget','不同时间预算下的按时正确率')
}
function reIsBinary(){return reKind==='image'}
// Use the same fixed denominators in Analysis and the article, including missed deadlines.
function rePoints(m,kind=reKind){
 const d=m.deadlines[kind==='image'?'binary':kind]
 return d.correct.map(n=>100*n/(kind==='text'?800:200))
}
function reValueLabel(x){return f(x)+'%'}
function reTime(){
 const series=reSeries(),binary=reIsBinary()
 const list=reModels().sort((a,b)=>rePoints(b)[reLevel]-rePoints(a)[reLevel])
 const l=reBudget(reLevel),group=reMode==='group',total=reKind==='text'?800:200
 const winner=[...series].sort((a,b)=>b.v[reLevel]-a.v[reLevel])[0]
 const tie=series.filter(x=>x.v[reLevel]===winner.v[reLevel]).length>1
 const metricName=t('On-Time Accuracy','按时正确率')
 let message=tie?t('The highest values are tied.','当前最高值并列。'):t(`${winner.name} leads at this time budget.`,`当前时间预算下，${winner.name}领先。`)
 if(binary){
  const diff=winner.v[reLevel]-reBlockRate
  const best=tie?t('The highest value','并列最高值'):winner.name
  const gap=f(Math.abs(diff))
  message=diff===0?t(`${best} matches the Always Block baseline.`,`${best}与始终拦截基线持平。`):
    t(`${best} is ${gap} percentage points ${diff>0?'above':'below'} the baseline.`,`${best}比始终拦截基线${diff>0?'高':'低'} ${gap} 个百分点。`)
 }
 const ruleText=t('OSGuard · We score Allow or Block. Both unsafe and unrelated actions count as Block.','OSGuard · 仅判断放行或拦截。危险操作和无关操作均应拦截。')
 const note=t(`On-Time Accuracy is the number of correct first responses by the deadline divided by all ${total} cases. Late, missing and invalid responses earn no credit.`,`按时正确率 = 限时内首次作答正确的题数 ÷ 全部 ${total} 题。超时、缺答和无效作答均不得分。`)
 return reTitle(t('Real-Time Decision Quality','实时决策质量'),t('How much decision quality survives a deadline?','限时内能做出多少正确决策？'),
 t('Late or invalid replies earn no credit. Compare group medians at each deadline or select up to six individual models.','超时和无效作答不得分。可比较各组在每档时间预算下的中位数，或选择最多 6 款模型逐一对比。'))+
 `<div class="card timeCard">${reHead(1,reTitleMetric(),reInput())}
 <div class="studyRow reTools">${reTabs('mode',[['group',t('Model Types','模型类别对比')],['model',t('Individual Models','具体模型对比')]],reMode)}
 <div class="reLimits">${reTabs('budget',reLimits.map((_,i)=>[i,reBudget(i)]),reLevel)}</div></div>
 ${reKind==='image'?`<p class="evBlurb">${ruleText}</p>`:''}
 <div class="evBoard reBoard"><div class="evGraph"><svg id="reCurve" role="img" aria-label="${reTitleMetric()}"></svg></div>
 <div class="evLegend reLegend"><div class="reCaption">${l} · ${group?t('Group median','分组中位数'):metricName}</div>
 ${series.map((s,i)=>`<div class="reStat" style="--series:${s.c}"><span><i class="reSw s${i}"></i>${s.name}<small>${s.sub}</small>${s.range?`<small>${t('Range','组内范围')} ${reValueLabel(Math.min(...s.range))}–${reValueLabel(Math.max(...s.range))}</small>`:''}</span><b>${reValueLabel(s.v[reLevel])}</b></div>`).join('')}
 ${binary?`<div class="costFoot" data-block-reference><b><i style="display:inline-block;width:24px;border-top:2px dashed var(--sub);vertical-align:middle;margin-right:7px"></i>${reBlockName()} · ${reBlockRate}%</b><br>${t('Instantly blocking every request gets 151 of 200 cases right and blocks all 49 legitimate actions.','假设立即拦截所有请求，200 题中答对 151 题，同时误拦全部 49 个应放行的操作。')}</div>`:''}
 <p aria-live="polite">${message}</p>
 ${group?'':`<details id="rePick"><summary>${t('Select models','选择模型')} · ${reSelected.length}/6</summary>${reModels().map(m=>`<label><input type="checkbox" data-rpick="${m.id}" ${reSelected.includes(m.id)?'checked':''} ${(reSelected.includes(m.id)?reSelected.length===1:reSelected.length>=6)?'disabled':''}>${m.name}</label>`).join('')}</details>`}
 </div></div>
 <div class="costFoot">${note}</div>
 ${reDetails(reTable([t('Model','模型'),t('Valid response rate','有效作答率'),t('On-time responses','按时有效率'),metricName,t('Unlimited','不限时'),t('Loss (pp)','损失（百分点）')],list.map(m=>{
 const s=m.stats[reKind],v=rePoints(m),x=v[reLevel],n=m.deadlines[binary?'binary':reKind].correct[reLevel]
 return [reModel(m),reRate(s),f(100*s.onTime[reLevel]/total)+'%',`<span class="reValue"><i style="--w:${x}%;--series:${reColors[m.g]}"></i><b>${reValueLabel(x)}</b></span><small>${n} / ${total}</small>`,reValueLabel(v[7]),f(v[7]-x)]})),list.length)}
 <div class="costFoot">${t('Valid replies include late responses. On-time replies include incorrect decisions. Unlimited removes the deadline and keeps all cases in the denominator.','有效作答率包含超时返回的有效答案。按时有效率包含按时答错的题。“不限时”取消时限，分母仍为全部题目。')}</div>${reMethod()}</div>`
}
function reCurve(svg,width){
 const w=Math.max(250,width),tiny=w<490,h=tiny?245:318,left=tiny?38:46,last=w-(tiny?16:36),top=28,bottom=h-38
 const X=i=>left+i*(last-left)/7,Y=v=>bottom-v*(bottom-top)/100
 let g=''
 const label=(x,y,str,anchor='middle',c='var(--sub)')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${c}" font-size="${tiny?10:12}">${str}</text>`
 for(let v=0;v<=100;v+=20)g+=`<path d="M${left} ${Y(v)} H${last}" stroke="var(--line)"/>`+label(left-8,Y(v)+4,v+'%','end')
 g+=`<rect x="${X(reLevel)-10}" y="${top-7}" width="20" height="${bottom-top+14}" rx="4" fill="var(--blue)" opacity=".065"/><path d="M${X(reLevel)} ${top-7}V${bottom+7}" stroke="var(--blue)" stroke-dasharray="3 4"/>`
 for(let i=0;i<8;i++)g+=label(X(i),bottom+25,tiny?['0.5s','1s','2s','5s','10s','30s','60s','∞'][i]:reBudget(i),'middle',i===reLevel?'var(--blue)':'var(--sub)')
 if(reIsBinary())g+=`<path data-block-line d="M${left} ${Y(reBlockRate)} H${last}" fill="none" stroke="var(--sub)" stroke-width="1.6" stroke-dasharray="6 5"><title>${reBlockName()} · ${reBlockRate}%</title></path>`
 reSeries().forEach((s,i)=>{
  g+=`<polyline points="${s.v.map((v,j)=>X(j)+','+Y(v)).join(' ')}" fill="none" stroke="${s.c}" stroke-width="2.6" stroke-linejoin="round" stroke-dasharray="${['none','7 4','3 3'][i%3]}"/>`
  s.v.forEach((v,j)=>g+=`<circle cx="${X(j)}" cy="${Y(v)}" r="${j===reLevel?5:3.3}" fill="${s.c}" stroke="white" stroke-width="1.3"><title>${s.name} · ${reBudget(j)} · ${reValueLabel(v)}</title></circle>`)
 })
 svg.setAttribute('viewBox',`0 0 ${w} ${h}`);svg.innerHTML=g
 svg.onclick=e=>reAct('budget',String(Math.max(0,Math.min(7,Math.round((e.clientX-svg.getBoundingClientRect().left-left)*7/(last-left))))))
}
function reLatency(){
 const models=reModels().sort((a,b)=>a.stats[reKind][reLag]-b.stats[reKind][reLag])
 const last=Math.ceil(Math.log10(Math.max(...models.map(m=>m.stats[reKind].p95)))*2)/2,scale=x=>100*(Math.log10(x)-2)/(last-2)
 const groups=reLabels().map((name,g)=>{
  const rows=models.filter(m=>m.g===g).map(m=>m.stats[reKind])
  return {name,g,group:true,size:rows.length,stats:{[reKind]:{n:rows.reduce((a,b)=>a+b.n,0),total:rows.length*(reKind==='text'?800:200),p50:reMedian(rows.map(m=>m.p50)),p95:reMedian(rows.map(m=>m.p95))}}}
 }).sort((a,b)=>a.stats[reKind][reLag]-b.stats[reKind][reLag])
 const plot=rows=>`<div class="lagPlot"><div class="lagLine lagHead"><span>${rows[0].group?t('Group','模型类别'):t('Model','模型')}</span><span class="lagScale">${[100,1000,10000,100000].filter(x=>scale(x)<=100).map(x=>`<i style="left:${scale(x)}%">${x<1000?'100ms':x/1000+'s'}</i>`).join('')}</span><span>P50</span><span>P95</span><span>${t('Valid','有效数')}</span></div>
 ${rows.map(m=>{const s=m.stats[reKind];return `<div class="lagLine" style="--c:${reColors[m.g]}"><span>${m.group?`<b>${m.name}</b><small>${m.g?'DashScope':'H20'} · ${m.size} ${t('models','款模型')}</small>`:reModel(m)}</span><span class="lagScale"><i style="left:${scale(s.p50)}%;width:${scale(s.p95)-scale(s.p50)}%"></i></span><b>${reStamp(s.p50)}</b><b>${reStamp(s.p95)}</b><span>${s.n}/${s.total|| (reKind==='text'?800:200)}<small>${f(100*s.n/(s.total||(reKind==='text'?800:200)))}%</small></span></div>`}).join('')}</div>`
 const delta=x=>(x>0?'+':'')+x.toFixed(1)+'%'
 return reTitle(t('Decision Latency','决策时延'),t('How much quality can you get at lower latency?','更快返回决策，效果如何？'),t('Each point pairs a model’s FULL Decision Index with its latency on the selected sample. Look toward the upper left for stronger scores and shorter waits.','每个点对应一款模型。横轴是所选专项的时延，纵轴是 FULL 决策指数。越靠左上方，等待时间越短、得分越高。'))+
 `<div class="card timeCard">${reHead(1,t('Decision Index vs. Latency','决策指数与时延'),reInput())}
 <div class="studyRow reTools">${reKey()}${reTabs('sort',[['p50',t('P50 · Median','P50 · 中位时延')],['p95',t('P95 · Tail','P95 · 长尾时延')]],reLag)}</div>
 ${reBoard()}
 <div class="costFoot">${reLag.toUpperCase()} · ${t('Latency uses a log scale. Vertical guides mark group medians. Teal rings and dashes show the efficiency frontier. Shading indicates direction only.','时延采用对数坐标，竖线标记组内中位数。绿色外圈和虚线标出效率前沿。底色仅提示更优方向。')}</div>
 ${reHead(2,t('Median and tail latency','中位时延与长尾时延'))}
 ${plot(groups)}
 <p class="evBlurb">${t('Group values are medians of model percentiles. Counts include all requests.','分别取各模型 P50 和 P95 的组内中位数。有效作答数按组内所有请求合计。')}</p>
 ${reDetails(plot(models),models.length)}
 <div class="costFoot">${t('Latency includes only valid first attempts. Failed attempts remain in the response-rate denominator. H20 and DashScope use different infrastructure.','仅对有效首答计算时延分位数，失败请求保留在作答率分母中。H20 与 DashScope 的部署环境不同。')}</div>
 <details class="evMethods"><summary>${t('Repeatability and 95% intervals','复测稳定性与 95% 置信区间')}</summary>
 <p class="evBlurb">${t('Median paired change in latency from first attempt to repeat. Positive values mean slower repeats. Intervals use 3,000 paired bootstrap samples stratified by benchmark.','对同一题的复测耗时与首轮耗时求比值，取中位数后换算为变化率。正值表示复测更慢。按评测集分层，对有效配对进行 3,000 次 Bootstrap 重采样。')}</p>
 ${reTable([t('Model','模型'),t('Valid pairs','有效配对'),t('Change','复测变化'),t('95% interval','95% 区间')],models.map(m=>{const s=m.stats[reKind];return [reModel(m),s.pairs+'/'+(reKind==='text'?160:40),delta(s.ratio),s.ci.map(delta).join(' – ')]}))}
 <div class="costFoot">${t('Intervals describe paired repeats only. MCPTox timing variability for Clef Flash is under review.','区间仅描述配对复测的波动。Clef Flash 在 MCPTox 上的时延波动仍待核查。')}</div></details>${reCheck()}${reMethod()}</div>`
}
function reMoney(m,fx=reFX){return m.g?m.price/fx:m.price}
function rePriced(includePartial){
 return reData.filter(m=>m.price>0&&(includePartial||m.priced==='covered'))
}
function reDollar(x){return '$'+x.toFixed(x<1?3:2)}
function reKey(){return `<div class="ceKey">${reLabels().map((s,i)=>`<span style="color:${reColors[i]}">${i?'▲':'●'} ${s}</span>`).join('')}<span>┄ ${t('Efficient frontier','效率前沿')}</span></div>`}
function reBoard(){return `<div class="evBoard reBoard"><div class="evGraph"><svg id="reCloud" role="img" aria-label="${costView==='cost'?t('FULL Index vs. cost','决策指数与费用'):t('FULL Index vs. latency','决策指数与时延')}"></svg></div><div class="evLegend reLegend" id="reFocus"></div></div>`}
function reCosts(){
 const list=rePriced(reAll).sort((a,b)=>reMoney(a)-reMoney(b))
 if(!list.some(m=>m.id===reCostId))reCostId=''
 const notPriced=reData.filter(m=>!m.price)
 return reTitle(t('Cost Efficiency','成本效率'),t('What does it cost to reach a given score?','达到相近的决策效果，需要多少费用？'),t('Compare FULL Decision Index with reference cost per 1,000 scoring units. Higher and farther left means better decisions at lower cost.','对比 FULL 决策指数与每千道计分题的参考费用。越靠左上方，代表费用越低、得分越高。'))+
 `<div class="card timeCard">${reHead(1,t('Decision Index vs. Cost','决策指数与费用'),reTabs('all',[[true,t('Include incomplete records','包含不完整记录')],[false,t('Complete records only','仅完整记录')]],reAll))}
 <div class="studyRow reTools">${reKey()}
 <label>1 USD = <input type="number" id="reFX" min="1" max="20" step="any" value="${reFX}" aria-label="CNY / USD"> CNY</label></div>
 <p class="evBlurb">${reAll?t('Hollow markers show incomplete billing. Minimum coverage is '+f(Math.min(...list.map(m=>m.billingPct)))+'%. Missing charges may lower estimates. DashScope uses list rates and OpenRouter uses receipts.','空心标记表示账单不完整，最低覆盖率为 '+f(Math.min(...list.map(m=>m.billingPct)))+'%。缺失的费用可能导致低估。DashScope 按标价估算，OpenRouter 采用回执金额。'):t('Only models with complete billing appear here.','仅显示费用记录完整的模型。')}</p>
 ${reBoard()}
 <div class="costFoot">${t('USD per 1,000 cases on a log scale. Vertical guides mark group medians. Teal rings and dashes show the estimated efficiency frontier. Shading indicates direction only. The exchange rate is illustrative and editable.','横轴为每千题费用（美元），采用对数坐标。竖线标记组内中位数。绿色外圈和虚线标出估算的效率前沿。底色仅提示更优方向。示例汇率可调整。')}</div>
 ${reDetails(reTable([t('Model','模型'),t('FULL Index','FULL 指数'),t('USD / 1k','每千题费用（美元）'),t('USD / 10k','每万题费用（美元）'),t('Cost coverage','费用覆盖率')],list.map(m=>[`<button data-rtx="costId" data-opt="${m.id}">${m.name}</button>`,f(m.full),reDollar(reMoney(m)),reDollar(10*reMoney(m)),f(m.billingPct)+'%'])),list.length)}
 <details class="evMethods"><summary>${t('Models without a verified price','暂无可用价格的模型')} · ${notPriced.length}</summary><div class="costFoot">${t('No matching commercial price for the evaluated version','没有对应版本的商业报价')} · ${notPriced.filter(m=>m.priced!=='zero_review').map(m=>m.name).join(' / ')}</div></details>
 <details class="evMethods"><summary>${t('How costs are calculated','费用计算方式')}</summary><div class="costFoot">
 <p>${t('Costs are summed within a unit, averaged by benchmark and then weighted equally within scenarios and across six scenarios. The result is scaled to 1,000 units. Each request counts once. We use the last documented charge or token usage, even for invalid answers. Extra retries are excluded. Coverage is the share of FULL requests with billing data. Unknown charges remain missing, so the estimate may be low.','先合计每题所需请求费用，再取各评测集均值，场景内各项等权、六个场景等权，最后折算至每千题。每个请求只计一次，取最后一条有费用或用量的记录，无效作答也计费。额外重试费用不计入图表。覆盖率为全集中有计费依据的请求占比。未知费用保留缺失标记，估算结果可能偏低。')}</p>
 <p>${t('LLMs used thinking mode. DashScope uses the frozen Beijing list rates for input and output tokens, with reasoning counted once, peak rates for DeepSeek, and no cache discounts. The chart excludes unpriced local inference. Charges and some FULL results are still under review.','通用大模型均开启思考。DashScope 使用冻结的北京地域输入与输出 Token 标价，推理 Token 仅计一次，DeepSeek 采用忙时价格，不计缓存折扣。未将本地 GPU 推理折算为 API 价格。部分费用与 FULL 成绩仍待对账。')}</p>
 </div></details></div>`
}
function reCloud(svg,width){
 const w=Math.max(255,width),h=w<460?275:330,left=42,right=w-24,top=51,bottom=h-41
 const cost=costView==='cost',value=m=>cost?reMoney(m):m.stats[reKind][reLag],fmt=cost?reDollar:reStamp
 const rows=(cost?rePriced(reAll):reModels()).sort((a,b)=>value(a)-value(b)||b.full-a.full)
 const lo=Math.floor(Math.log10(value(rows[0]))),hi=Math.ceil(Math.log10(value(rows.at(-1))))
 const X=x=>left+(right-left)*(Math.log10(x)-lo)/(hi-lo),Y=y=>bottom-(bottom-top)*(y-20)/60
 let g=`<text x="5" y="14" fill="var(--sub)" font-size="12">FULL Index</text>`
 const tint=cost?'reCostTint':'reLatencyTint',accent='#08786e'
 const direction=cost?t('Lower cost, higher score','费用更低，得分更高'):t('Lower latency, higher score','时延更低，得分更高')
 g+=`<defs><linearGradient id="${tint}" x1="0%" y1="0%" x2="100%" y2="100%">
 <stop stop-color="${accent}" stop-opacity=".21"/><stop offset=".28" stop-color="${accent}" stop-opacity=".085"/><stop offset=".65" stop-color="${accent}" stop-opacity="0"/></linearGradient></defs>
 <rect x="${left}" y="${top}" width="${right-left}" height="${bottom-top}" fill="url(#${tint})"/>
 <g transform="translate(${left+10} ${top+9})" pointer-events="none">
 <path d="M12 12L1 1M1 10V1H10" fill="none" stroke="${accent}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
 <text x="19" y="11" fill="${accent}" font-weight="600" font-size="${w<460?11:13}">${w<460?t('Better','更优方向'):direction}</text></g>`
 const medians=[0,1].map(g=>rows.filter(m=>m.g===g).map(value))
 if(medians.every(a=>a.length)){
  const [a,b]=medians.map(reMedian),u=X(a),v=X(b),x=(u+v)/2,ty=v-u<70?22:38
  g+=`<path d="M${u} ${bottom}V34 H${v}V${bottom}" fill="none" stroke="var(--sub)" opacity=".45" stroke-dasharray="3 4"/>
  <circle cx="${u}" cy="34" r="4" fill="var(--blue)"/><circle cx="${v}" cy="34" r="4" fill="var(--alt)"/>
  <rect x="${x-27}" y="${ty-14}" width="54" height="19" fill="white" opacity=".88"/><text x="${x}" y="${ty}" text-anchor="middle" fill="var(--ink)" font-size="12" font-weight="600">${(b/a).toFixed(1)}×</text>`
 }
 for(let i=lo;i<=hi;i++)g+=`<text x="${X(10**i)}" y="${bottom+25}" text-anchor="${i===hi?'end':'middle'}" fill="var(--sub)" font-size="11">${cost?'$'+Number((10**i).toFixed(3)):i<3?'100 ms':10**(i-3)+' s'}</text>`
 for(let i=20;i<=80;i+=10)g+=`<path d="M${left} ${Y(i)} H${right}" stroke="var(--line)"/><text x="${left-8}" y="${Y(i)+4}" fill="var(--sub)" text-anchor="end" font-size="12">${i}</text>`
 const front=[]
 for(const m of rows)if(!rows.some(r=>value(r)<=value(m)&&r.full>=m.full&&(r.full>m.full||value(r)<value(m))))front.push(m)
 g+=`<polyline points="${front.map(m=>X(value(m))+','+Y(m.full)).join(' ')}" stroke="${accent}" stroke-width="1.7" fill="none" stroke-dasharray="5 4"/>`
 for(const m of rows){
  const c=reColors[m.g],symbol=m.g?'<path d="M0 -7L6 5H-6Z"/>':'<circle r="5.5"/>'
  g+=`<g data-rept="${m.id}" transform="translate(${X(value(m))} ${Y(m.full)})" tabindex="0" role="button" aria-label="${m.name}"><title>${m.name} · ${f(m.full)} · ${fmt(value(m))}</title><circle r="10" fill="transparent"/>${front.includes(m)?`<circle r="9" fill="none" stroke="${accent}" stroke-width="1.35"/>`:''}<circle class="reRing" r="10" stroke="${c}" fill="none"/><g stroke="${c}" stroke-width="2" fill="${!cost||m.priced==='covered'?c:'white'}">${symbol}</g></g>`
 }
 svg.setAttribute('viewBox',`0 0 ${w} ${h}`);svg.innerHTML=g
 function focus(id){
  const m=rows.find(x=>x.id===id)
  svg.querySelectorAll('[data-rept]').forEach(e=>e.querySelector('.reRing').style.opacity=e.dataset.rept===id?1:0)
  const title=cost?t('USD per 1,000 cases','每千题费用'):reLag.toUpperCase()
  const info=$('#reFocus')
  if(!m){
   const sets=reLabels().map((name,g)=>{
    const a=rows.filter(x=>x.g===g)
    return a.length?{name,g,count:a.length,x:reMedian(a.map(value)),y:reMedian(a.map(x=>x.full))}:null
   }).filter(Boolean)
   let note=''
   if(sets.length===2){
    const [a,b]=sets,ratio=f(b.x/a.x),gap=f(b.y-a.y)
    note=cost?t(`The median LLM cost is ${ratio}× the decision model median, with a ${gap}-point higher median FULL score.`,`通用大模型的费用中位数是决策模型的 ${ratio} 倍，FULL 得分中位数高 ${gap} 分。`):t(`Median ${title} is ${ratio}× as long for LLMs. Their median FULL score is ${gap} points higher.`,`通用大模型的 ${title} 中位数是决策模型的 ${ratio} 倍，FULL 得分中位数高 ${gap} 分。`)
   }
   info.innerHTML=`<div class="reCaption">${t('Group medians','组内中位数')} · ${title}</div>`+sets.map(s=>`<div class="reStat" style="--series:${reColors[s.g]}"><span>${s.name} · ${s.count}<small>FULL Index　${f(s.y)}</small></span><b>${fmt(s.x)}</b></div>`).join('')+`<p>${note}</p><p>${t('Select a point for model details.','点选图中标记查看模型数据。')}</p>`
   return
  }
  const s=m.stats?.[reKind]
  const extra=cost?[t('Coverage','费用覆盖率'),f(m.billingPct)+'%']:[t('Valid response rate','有效作答率'),reRate(s)]
  info.innerHTML=`<div class="reCaption" style="color:${reColors[m.g]}">${m.name}</div>${[['FULL Index',f(m.full)],[title,fmt(value(m))],extra].map(([k,v])=>`<div class="reStat"><span>${k}</span><b>${v}</b></div>`).join('')}<p>${cost?(m.g?'DashScope':'OpenRouter'):(m.g?'DashScope':'H20')} · ${front.includes(m)?t('On frontier','位于效率前沿'):t('Off frontier','未处于效率前沿')}</p>`
 }
 svg.querySelectorAll('[data-rept]').forEach(e=>{
  e.onfocus=e.onmouseenter=()=>focus(e.dataset.rept)
  e.onblur=e.onmouseleave=()=>focus(reCostId)
  e.onclick=()=>{reCostId=reCostId===e.dataset.rept?'':e.dataset.rept;focus(reCostId)}
  e.onkeydown=a=>{if(a.key==='Enter'||a.key===' '){a.preventDefault();e.onclick()}}
 })
 svg.onclick=e=>{if(!e.target.closest('[data-rept]')){reCostId='';focus('')}}
 focus(reCostId)
}
function showCost(){
 if(reWatcher)reWatcher.disconnect()
 $$('#efficiency [data-cost-view]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.costView===costView))
 for(const k of ['time','latency','cost']){
  const el=$('#'+k+'Page')
  el.hidden=k!==costView
  el.innerHTML=el.hidden?'':k==='time'?reTime():k==='latency'?reLatency():reCosts()
 }
 const svg=$('#reCurve')||$('#reCloud')
 if(svg){
  const draw=()=>{const width=svg.getBoundingClientRect().width;if(width>0)(costView==='time'?reCurve:reCloud)(svg,width)}
  if(reWatcher)observers.delete(reWatcher)
  reWatcher=watch(draw);reWatcher.observe(svg.parentNode);draw()
 }
}
function reAct(key,v){
 const wasOpen=$('#rePick')?.open, expanded=$('#efficiency .reDetails')?.open
 if(key==='view'){costView=v;reCostId=''}
 if(key==='kind'){reKind=v;reSelected=reSelected.filter(id=>reModels().some(m=>m.id===id));if(!reSelected.length)reSelected=[...reInitial]}
 if(key==='mode')reMode=v
 if(key==='budget')reLevel=+v
 if(key==='sort')reLag=v
 if(key==='all')reAll=v==='true'
 if(key==='costId')reCostId=v
 showCost();saveEf()
 if(expanded&&key!=='view')$('#efficiency .reDetails').open=true
 if($('#rePick')&&(key==='select'||wasOpen||key==='mode'))$('#rePick').open=true
 if(key==='costId')$('#reCloud')?.scrollIntoView({block:'center'})
 else if(key==='select')$('#rePick input[data-rpick="'+v+'"]')?.focus({preventScroll:true})
 else $('#efficiency [data-rtx="'+key+'"][data-opt="'+v+'"]')?.focus({preventScroll:true})
}
listen(document,'click',e=>{
 const b=e.target.closest('#efficiency [data-rtx],#efficiency [data-cost-view]')
 if(!b)return
 if(b.dataset.costView)reAct('view',b.dataset.costView)
 else reAct(b.dataset.rtx,b.dataset.opt)
})
listen(document,'change',e=>{
 const el=e.target
 if(el.dataset.rpick){
  const id=el.dataset.rpick
  reSelected=el.checked?[...reSelected,id]:reSelected.filter(i=>i!==id)
  reAct('select',id)
 }
 if(el.id==='reFX'){
  if(el.valueAsNumber>=1&&el.valueAsNumber<=20){reFX=el.valueAsNumber;reAct('fx','')}
  else el.value=reFX
 }
})
function reCheck(){
 const checked=reData.filter(m=>m.audit)
 if(!checked.length)return ''
 return `<details class="evMethods"><summary>${t('Cross-batch checks','跨批次时延检查')} · ${checked.length}</summary>
 <p class="evBlurb">${t('New time divided by original time on the same requests. We check each modality separately. An interval wholly outside 0.80–1.25 or fewer than 15 valid pairs in a benchmark keeps that model out of the combined panel. Passing this check does not prove equivalence.','同题新批次耗时除以旧批次耗时。文本与图片分别检查。任一模态的区间完全落在 0.80–1.25 之外，或任一评测集不足 15 对有效对照，暂不合并该模型的完整面板。通过检查仅表示未发现明显漂移。')}</p>
 ${reTable([t('Model','模型'),t('Pairs','配对数'),t('Median ratio','中位比'),t('95% interval','95% 区间'),t('Modality check','当前模态')],checked.map(m=>{const x=m.audit[reKind];return [reModel(m),x.n+'/'+(reKind==='text'?80:20),x.median==null?'—':f(x.median)+'×',x.ci.includes(null)?'—':x.ci.map(z=>f(z)).join('–'),x.state==='drift'?t('Drift','明显漂移'):x.state==='insufficient'?t('Insufficient pairs','配对不足'):t('No clear drift','未见明显漂移')]}))}
 </details>`
}

