// All comparisons use the selected release split. Private only supplies six scenario scores.
let manualPair=false
function defaultPair(){return data().models.slice().sort((a,b)=>b.index-a.index).slice(0,2).map(idx)}
function selectSplit(value){
 scope=value
 if(!manualPair)pair=defaultPair()
}
function differenceNote(a,b){
 const diffs=keys.map((k,i)=>({i,gap:a.scenes[k]-b.scenes[k]}))
 const wins=diffs.filter(d=>d.gap>0).length,losses=diffs.filter(d=>d.gap<0).length
 const biggest=diffs.slice().sort((x,y)=>Math.abs(y.gap)-Math.abs(x.gap))[0]
 const lead=a.index>=b.index?a:b
 const gap=Math.abs(a.index-b.index)
 const verdict=gap<.005?t('The two scores are equal to two decimal places.','两个模型的总分保留两位小数后相同。'):t(`<strong>${lead.name}</strong> leads by <strong>${f(gap)}</strong> points.`,`<strong>${lead.name}</strong> 总分领先 <strong>${f(gap)}</strong> 分。`)
 const balance=wins===3&&losses===3?t('Each model leads in three scenarios.','两个模型各在三个场景领先。'):t(`A leads in ${wins} ${wins===1?'scenario':'scenarios'} and B in ${losses}.`,`A 在 ${wins} 个场景领先，B 在 ${losses} 个场景领先。`)
 const key=area(biggest.i),best=biggest.gap>0?a:b
 const edge=Math.abs(biggest.gap)<.005?'':t(`The largest gap is in <strong>${key}</strong>, where ${best.name} leads by ${f(Math.abs(biggest.gap))} points.`,`「<strong>${key}</strong>」分差最大，${best.name} 领先 ${f(Math.abs(biggest.gap))} 分。`)
 return `<p class="pairNote" aria-live="polite">${verdict} ${balance} ${edge}</p>`
}
function deltaPlot(x,y,limit){
 const d=x-y
 return `<span class="diffCell"><i class="diffTrack" aria-hidden="true"><i class="${d<0?'left':'right'}" style="width:${50*Math.abs(d)/limit}%"></i></i><b>${plus(d)}</b></span>`
}

let mapMode='cards',mapRank=false,sortIndex=-1,sortDirection=-1
function currentMode(){return mapMode}
function viewChoice(key,values,selected){
 return `<div class="homeSwitch" role="group" aria-label="${key==='view'?t('Scenario view','场景视图'):t('Heatmap metric','热力图指标')}">${values.map(([v,label])=>`<button type="button" data-map-${key}="${v}" aria-pressed="${v===selected}">${label}</button>`).join('')}</div>`
}
function scenarioHead(){
 const mode=currentMode()
 return `<div class="head scenarioHead"><div><h2>${t('All scenarios','全部场景')}</h2>${metricTag()}</div><div class="actions">
 ${viewChoice('view',[['heat',t('Heatmap','热力图')],['cards',t('Cards','卡片')]],mode)}${splitMenu('catalogSplit')}</div></div>`
}
function shade(value){
 // Fixed 0–100 scale for scores. Rank 1 is always darkest in rank view.
 const ramp=[[251,249,255],[233,225,250],[203,180,244],[154,110,222],[113,58,186],[66,25,125]]
 const x=Math.min(5,Math.max(0,value/20)),j=Math.min(4,Math.floor(x))
 const rgb=ramp[j].map((c,i)=>Math.round(c+(ramp[j+1][i]-c)*(x-j)))
 const luminance=rgb.map(c=>Math.pow((c/255+.055)/1.055,2.4)).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0)
 return `background:rgb(${rgb.join(',')});color:${luminance<.182?'#fff':'#1d122e'}`
}
function heatmap(){
 const ms=data().models
 const columns=[t('Overall','总分'),...keys.map((_,i)=>area(i))]
 const get=(m,j)=>j<0?m.index:m.scenes[keys[j]]
 const rows=ms.slice().sort((a,b)=>sortDirection*(get(a,sortIndex)-get(b,sortIndex)))
 const heading=columns.map((label,i)=>{
  const j=i-1,sorted=j===sortIndex
  const dir=sorted?(sortDirection===-1?'descending':'ascending'):'none'
  return `<th data-col="${i}" scope="col" aria-sort="${mapRank&&sorted?(dir==='ascending'?'descending':'ascending'):dir}"><button data-map-sort="${j}" aria-label="${t('Sort by ','排序依据 · ')+label}">${label}<span aria-hidden="true">${sorted?((sortDirection===-1)!==mapRank?'↓':'↑'):'↕'}</span></button></th>`
 }).join('')
 const body=rows.map(m=>{
  const cells=columns.map((label,i)=>{
   const v=get(m,i-1),rank=1+ms.filter(other=>get(other,i-1)>v).length
   const info=`${m.name} · ${label} · ${f(v)} · #${rank}`
   const tone=mapRank?100*(ms.length-rank)/(ms.length-1):v
   return `<td data-col="${i}" style="${shade(tone)}" title="${esc(info)}">${mapRank?'#'+rank:f(v)}</td>`
  }).join('')
  const label=t(`Compare ${m.name}`,`对比 ${m.name}`)
  return `<tr><th scope="row"><button data-vs="${idx(m)}" title="${esc(label)}" aria-label="${esc(label)}">${glyph(m)}<span>${m.name}</span>${icon('swap',14)}</button></th>${cells}</tr>`
 }).join('')
 return `<div class="card heatPanel">
 <div class="heatBar"><div class="heatKey"><span>${mapRank?t('Rank','名次'):shortMetric()}</span>${mapRank?'#'+ms.length:'0'} <i style="background:linear-gradient(90deg,${[0,20,40,60,80,100].map(n=>shade(n).split(';')[0].slice(11)).join(',')})"></i> ${mapRank?'#1':'100'}</div>
 ${viewChoice('metric',[['index',t('Score','分数')],['rank',t('Rank','排名')]],mapRank?'rank':'index')}</div>
 <div class="heatScroll"><table class="heatGrid" aria-label="${scopeName(scope)} · ${t('Model and scenario scores','模型与场景成绩')}"><thead><tr><th scope="col">${t('Decision model','决策模型')}</th>${heading}</tr></thead><tbody>${body}</tbody></table></div>
 <div class="heatFoot">${t('Select a column to sort or a model to compare.','点击列标题排序，点击模型名称进行对比。')}<button data-map-reset>${t('Reset sorting','重置排序')} ${icon('sort',14)}</button></div></div>`
}
function refreshScenarios(){
 const sc=$('#scenarios'),x=sc.querySelector('.heatScroll')?.scrollLeft||0
 const active=document.activeElement
 const key=['data-map-view','data-map-metric','data-map-sort','data-map-reset'].find(k=>active?.hasAttribute(k))
 catalog()
 const pane=sc.querySelector('.heatScroll')
 if(pane)pane.scrollLeft=x
 if(key)sc.querySelector(`[${key}="${active.getAttribute(key)}"]`)?.focus({preventScroll:true})
}
function mapAction(d){
 if(d.mapView)mapMode=d.mapView
 else if(d.mapMetric)mapRank=d.mapMetric==='rank'
 else if(d.mapSort!==undefined){
  const i=Number(d.mapSort)
  sortDirection=i===sortIndex?-sortDirection:-1
  sortIndex=i
 }else if(d.mapReset!==undefined){sortIndex=-1;sortDirection=-1}
 else return false
 refreshScenarios()
 return true
}
const mapRoot=$('#scenarios')
function highlightColumn(cell){
 mapRoot.querySelectorAll('.heatFocus').forEach(c=>c.classList.remove('heatFocus'))
 if(cell)mapRoot.querySelectorAll(`[data-col="${cell.dataset.col}"]`).forEach(c=>c.classList.add('heatFocus'))
}
for(const evt of ['pointerover','focusin'])mapRoot.addEventListener(evt,e=>highlightColumn(e.target.closest('[data-col]')))
for(const evt of ['pointerleave','focusout'])mapRoot.addEventListener(evt,()=>highlightColumn(null))

