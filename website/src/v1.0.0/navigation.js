const detectionTabs=['security','auprc','low-fpr','prevalence']
const analysisTabs=[...detectionTabs,'robustness','efficiency']
let contrastSet='POLAR-Bench'
const contrasts=['POLAR-Bench','MASDrift','AuthGateBench','Pre-Exec Bench','Wiqaia PolicyBench']
const homeSections=['overview','leaderboard','compare','scenarios']
const standalone=['benchmarks','evaluate']
let page='home',analysisTab=analysisTabs[0]
function url(section){
 const search=new URLSearchParams({lang:zh?'zh':'en',split:scope})
 if(selectedMetric!=='index')search.set('metric',selectedMetric)
 if(analysisTabs.includes(section))search.set('split','public')
 if(section==='robustness')search.set('test',contrastSet)
 if(section==='benchmarks'){
  search.set('split','public')
  if(directoryView==='table')search.set('view','table')
  if(category>=0)search.set('category',category)
  if(rtCase>0)search.set('example',rtCase)
 }
 if(section==='efficiency')for(const [k,v] of Object.entries(effParams()))search.set(k,v)
 if(homeSections.includes(section)){
  if(target)search.set('rank',areaZH[keys.indexOf(target)]||target)
  if(!chartMode)search.set('display','table')
  if(mapMode==='heat')search.set('heatmap',mapRank?'rank':'score')
 }
 if(manualPair&&homeSections.includes(section))search.set('compare',pair.map(i=>ids[i]).join(','))
 return location.href.split('#')[0]+'#'+section+'?'+search
}
function now(){
 if(page==='analysis')return analysisTab
 if(page==='blog')return page
 if(standalone.includes(page))return page
 if($('#scenarios').getBoundingClientRect().top<145)return 'scenarios'
 if($('#compare').getBoundingClientRect().top<145)return 'compare'
 if($('#leaderboard').getBoundingClientRect().top<145)return 'leaderboard'
 return 'overview'
}
function mark(){
 if(page==='blog'){
  const box=$('#blog'),offset=$('header').offsetHeight+'px'
  if(box.style.getPropertyValue('--methodHeaderHeight')!==offset)box.style.setProperty('--methodHeaderHeight',offset)
  markMethod()
 }
 const nav=page==='home'?'leaderboard':page
 $$('header nav a').forEach(a=>a.classList.toggle('here',a.hash==='#'+nav))
}
function showSection(s){
 if(s==='blog'||methodIds.includes(s))fillBlog()
 page=analysisTabs.includes(s)||s==='analysis'?'analysis':methodIds.includes(s)||s==='blog'?'blog':standalone.includes(s)?s:'home'
 if(analysisTabs.includes(s))analysisTab=s
 for(const id of [...homeSections,'analysis','blog',...standalone]){
  $('#'+id).hidden=homeSections.includes(id)?page!=='home':page!==id
 }
 if(page==='analysis'){
  for(const id of analysisTabs)$('#'+id).hidden=id!==analysisTab
  const detection=detectionTabs.includes(analysisTab)
  $('#detectionViews').hidden=!detection
  $$('.dNav a').forEach(a=>a.setAttribute('aria-current',a.hash==='#'+(detection?'security':analysisTab)?'page':'false'))
  $$('#detectionViews a').forEach(a=>a.setAttribute('aria-current',a.hash==='#'+analysisTab?'page':'false'))
  requestAnimationFrame(()=>{if(page==='analysis'){efLayout();placeSecLabels()}})
 }
 mark()
}
const methodDestination=fragment=>{
 if(fragment==='methodology')return 'blog'
 if(fragment.startsWith('method-')){
  const key=fragment.slice(7)
  return ['framework','construction','scenarios','scoring'].includes(key)?'blog-'+key:['sets','reproduction','quality','splits','units'].includes(key)?'blog-construction':'blog-scoring'
 }
 return fragment
}
function go(s,save=true){
 s=methodDestination(s)
 if(s==='explore')s='benchmarks'
 if(s==='leaderboard')board()
 if(s==='compare')compare()
 if(s==='analysis')s=analysisTab
 showSection(s)
 if(save)history.pushState(null,'',url(s))
 if(methodIds.includes(s)){
  const heading=$('#'+s)
  $('#blog').style.setProperty('--methodHeaderHeight',$('header').offsetHeight+'px')
  heading.focus({preventScroll:true})
  heading.scrollIntoView({block:'start'})
 }
 else if(s==='overview'||s===page||analysisTabs.includes(s))window.scrollTo(0,0)
 else $('#'+s)?.scrollIntoView()
 mark()
}
function render(){
 pageTop();overview();board();compare();catalog();methods();diagnostics()

}
function restore(){
 p=read();zh=p.get('lang')==='zh'
 scope=location.hash.startsWith('#benchmarks')?'private':scopes.includes(p.get('split'))?p.get('split'):'private'
 const fragment=location.hash.slice(1).split('?')[0]
 const s=methodDestination(fragment)
 if(s==='efficiency'){restoreCost(p);if(costView==='history')controls.effSet=pick(['all',...diag.tasks],p.get('sample'))}
 if(s==='robustness')contrastSet=pick(contrasts,p.get('test'))
 selectedMetric=pick(metrics,p.get("metric"))
 const candidates=[...new Set((p.get('compare')||'').split(',').map(v=>ids.indexOf(v)).filter(i=>i>=0&&available(i)))]
 manualPair=candidates.length>1;pair=manualPair?candidates:defaultPair()
 target=keys[areaZH.indexOf(p.get('rank'))]||p.get('rank')||''
 if(!keys.includes(target)&&!bench(target))target=''
 category=/^[0-5]$/.test(p.get('category')||'')?Number(p.get('category')):-1
 chartMode=p.get('display')!=='table';q='';searchOpen=false
 mapMode=p.has('heatmap')?'heat':'cards'
 mapRank=p.get('heatmap')==='rank'
 directoryView=p.get('view')==='table'?'table':'cards'
 restoreMap(p)
 const dest=s==='overview'&&p.has('step')?'explore':[...homeSections,...analysisTabs,...methodIds,'blog','explore','analysis',...standalone].includes(s)?s:'overview'
 render();go(dest,false)
 if(methodIds.includes(dest)){
  const anchor=location.hash
  requestAnimationFrame(()=>document.fonts.ready.then(()=>requestAnimationFrame(()=>{
   const heading=$('#'+dest)
   if(location.hash===anchor&&page==='blog'&&document.activeElement===heading&&Math.abs(heading.getBoundingClientRect().top)<340){
    heading.scrollIntoView({block:'start'})
    markMethod()
   }
  })))
 }
 if(dest==='compare'&&document.fonts.status==='loading'){
  const anchor=location.hash
  document.fonts.ready.then(()=>{
   if(location.hash===anchor&&page==='home'&&Math.abs($('#compare').getBoundingClientRect().top)<160)$('#compare').scrollIntoView()
  })
 }
 if(dest==='benchmarks'||dest==='explore'){
  history.replaceState(null,'',url('benchmarks'))
  const b=p.get('bench')
  if(b)showProfile(b)
  else if(directoryView==='table')$('#directory').scrollIntoView()
 }else if(fragment!==s)sync(dest)
 else if(p.has('split')&&!scopes.includes(p.get('split')))sync(dest)
 else if(p.has('rank')&&!target||p.has('bench')||p.has('detail')||page==='analysis')sync()
}
function sync(section=now()){history.replaceState(null,'',url(section))}
actions.lang=()=>{
 const s=now()
 const method=s==='blog'?$('.methodMenu [aria-current]')?.hash.slice(1):null
 const startAt=method&&scrollY<75
 const offset=method?$('#'+method).getBoundingClientRect().top:0
 zh=!zh;render();showSection(s)
 if(method){
  if(startAt)window.scrollTo(0,0)
  else window.scrollBy(0,$('#'+method).getBoundingClientRect().top-offset)
  markMethod()
 }
 history.replaceState(null,'',url(method&&!startAt?method:s))
}
actions.find=()=>{searchOpen=!searchOpen;q='';board();$('.findModels input')?.focus({preventScroll:true})}
actions.toggleChart=()=>{chartMode=!chartMode;board();sync()}
actions.swap=()=>{manualPair=true;pair.reverse();compare();sync('compare')}
listen(document,'click',e=>{
 const el=e.target.closest('button,a,[data-area],[data-check]')
 if(!e.target.closest('header'))$('nav').classList.remove('open')
 if(!el||e.defaultPrevented)return
 const d=el.dataset
 if(d.scoreView){chooseMetric(d.scoreView,el.closest('th')!==null);return}
 if(d.runtimeLink!==undefined){
  if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return
  e.preventDefault()
  const i=Number(d.runtimeLink)
  rtChoose(i)
  go('benchmarks')
  if(i>=0){
   $('#explore').scrollIntoView({block:'start'})
   $('#rtTitle').setAttribute('tabindex','-1')
   $('#rtTitle').focus({preventScroll:true})
  }else{
   $('#catalogIntro h2').setAttribute('tabindex','-1')
   $('#catalogIntro h2').focus({preventScroll:true})
  }
  return
 }
 if(d.catalog!==undefined){
  e.preventDefault();rtChoose(+d.catalog);go('benchmarks');$('#directory').scrollIntoView();return
 }
 if(d.filter!==undefined){
  rtChoose(+d.filter)
  $('#directory [aria-pressed=true]').focus({preventScroll:true})
  sync();return
 }
 if(el.hash&&el.getAttribute('href').startsWith('#')){
  if(e.ctrlKey||e.metaKey||e.shiftKey)return
  e.preventDefault();$('nav').classList.remove('open')
  // Parameterized links carry a language, view or benchmark in the fragment.
  if(el.hash.includes('?')){
   history.pushState(null,'',el.hash)
   restore()
   return
  }
  if(['#benchmarks','#explore'].includes(el.hash)){rtChoose(-1)}
  go(el.hash.slice(1));return
 }
 if(handleExplore(el))return
 if(el.closest('.findings')&&(d.act==='leaders'||d.area!==undefined)){
  selectedMetric='index';manualPair=false;selectSplit('public');target='';q='';searchOpen=false;board();compare();catalog()
 }
 if(mapAction(d)){sync('scenarios');return}
 if(d.act)actions[d.act]()
 else if(d.area!==undefined){target=keys[+d.area];q='';searchOpen=false;go('leaderboard')}
 else if(d.vs!==undefined){manualPair=true;let i=+d.vs;pair=[i,pair[0]===i?pair[1]:pair[0]];go('compare')}
 else if(d.remove!==undefined){manualPair=true;pair=pair.filter(i=>i!==+d.remove);compare();sync('compare')}
 else if(d.expand!==undefined){
  const expanded=el.getAttribute('aria-expanded')==='true'
  el.setAttribute('aria-expanded',String(!expanded))
  $$('[data-sub="'+d.expand+'"]').forEach(tr=>tr.hidden=expanded)
 }
 else if(d.bench)showProfile(d.bench)
 else if(d.model!==undefined)showModel(+d.model)
})
listen(document,'change',e=>{
 const o=e.target
 if(Object.hasOwn(controls,o.id)){changeDiagnostic(o.id,o.value);return}

 if(o.id==='methodJump'){if(o.value)go(o.value);return}

 if(o.id==='rankTarget'){target=o.value;board()}
 else if(['boardSplit','catalogSplit','compareSplit'].includes(o.id)){
  const anchor=o.closest('section')
  const before=anchor.getBoundingClientRect().top
  if(!scopes.includes(o.value))return
  selectSplit(o.value)
  if(target&&!keys.includes(target)&&!bench(target))target=keys[topicArea(target)]
  board();compare();catalog()
  
  if(anchor.id!=='leaderboard')window.scrollBy(0,anchor.getBoundingClientRect().top-before)
  sync(anchor.id);return
 }else if(o.id==='addModel'){manualPair=true;pair.push(+o.value);compare()}
 else if(/^model[01]$/.test(o.id)){manualPair=true;let j=+o.id.at(-1);if(pair[1-j]===+o.value)pair.reverse();else pair[j]=+o.value;compare()}
 else return
 sync(o.id==='rankTarget'?'leaderboard':'compare')
})
listen(document,'input',e=>{if(e.target.type==='search'){q=e.target.value;rows()}})
listen(document,'keydown',e=>{if(e.target.matches('.node')&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))}})
$('dialog').onclick=e=>{if(e.target===$('dialog'))$('dialog').close()}
$('dialog').addEventListener('close',releaseProfile)
listen(window,'scroll',mark,{passive:true})
listen(window,'popstate',()=>{
 if($('dialog').open){activeProfile='';$('dialog').classList.remove('profile');$('dialog').close()}
 restore()
})
restore()
}
start(null)
