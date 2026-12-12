const reject=reason=>({allowed:false,reason});
const MODES=['local-semantic-mock','ai-assisted-mock'];
const DESTINATIONS=['Library','Discover','Collections','Index & System','Settings'];
const LAYOUTS=['Gallery','Discovery','Research'];
const findSource=(s,id)=>s.fixture.sources.find(x=>x.id===id);
const findCandidate=(s,id)=>s.fixture.candidates.find(x=>x.id===id);
const currentSource=s=>findSource(s,s.selectedSourceId);
const selected=s=>findCandidate(s,s.session.selectedId);
const sourceForContext=s=>s.prefs.destination==='Library'?currentSource(s):findSource(s,selected(s)?.sourceId);
export function sourceSamples(s){const source=sourceForContext(s);return source&&source.actionCapabilities.inspectCached.allowed?s.fixture.samples.filter(p=>p.sourceId===source.id):[]}
export function localSamples(s){const h=selected(s);return s.prefs.destination!=='Library'&&h&&canPerform(s,h.id,'preview').allowed?s.fixture.localRequestedSamples.filter(p=>p.candidateId===h.id):[]}
const firstSourceSample=(s,id)=>s.fixture.samples.find(x=>x.sourceId===id)?.id??null;
const restoreSourceSample=(s,id)=>s.sourceSampleById[id]??firstSourceSample(s,id);
const defaultLocal=(s,id)=>s.fixture.localRequestedSamples.some(x=>x.candidateId===id)?s.fixture.initialSampleId:null;
export function createState(fixture){if(!fixture?.synthetic||fixture.version!=='fixture-v1.1')throw Error('Only frozen synthetic fixture-v1.1 is supported');return {fixture,session:{...fixture.session,rankedIds:[...fixture.session.rankedIds],phase:'ready',resultGeneration:'G1',resultQuery:fixture.session.query,resultEffectiveQuery:fixture.session.effectiveQuery},prefs:{...fixture.presentationPreferences},collection:[],selectedSourceId:'S01',sourceSampleId:'S01-P1',sourceSampleById:{S01:'S01-P1'},localSampleId:fixture.initialSampleId,candidateSampleScope:'local',filter:'',localAvailable:true,aiAvailable:false,collectionReturn:'Discover'}}
export function relativeSeconds(point){if(point?.kind!=='fixtureNativePoint')return null;const {pts,originPts,timebaseNumerator:n,timebaseDenominator:d}=point;if(![pts,originPts,n,d].every(Number.isSafeInteger)||n<=0||d<=0||pts<originPts)return null;const v=(pts-originPts)*n/d;return Number.isFinite(v)?v:null}
export function timeLabel(seconds,ms=false){if(!Number.isFinite(seconds)||seconds<0)return 'Unknown';const total=Math.round(seconds*1000);const h=Math.floor(total/3600000),m=Math.floor(total/60000)%60,s=Math.floor(total/1000)%60;return (h?String(h).padStart(2,'0')+':':'')+String(m).padStart(2,'0')+':'+String(s).padStart(2,'0')+(ms?'.'+String(total%1000).padStart(3,'0'):'')}
export function displayTime(point){if(point?.kind==='approximateSeconds'){if(!Number.isFinite(point.start)||!Number.isFinite(point.end)||point.start<0||point.end<point.start)return 'Unknown';return '≈ '+timeLabel(point.start)+'–'+timeLabel(point.end)}const sec=relativeSeconds(point);return sec===null?'Unknown':timeLabel(sec,true)}
export function catalogResults(s){const q=s.filter.trim().toLocaleLowerCase();return s.fixture.sources.filter(x=>x.label.toLocaleLowerCase().includes(q))}
export function coverageSummary(s){const p=s.fixture.cases.catalogPagination;return {shown:p.generatedIds.slice(0,p.pageSize).length,total:p.total}}
export function projectResults(s){const items=s.session.rankedIds.map(id=>findCandidate(s,id)).filter(Boolean);if(!s.prefs.grouped)return {kind:'flat',items};const groups=new Map();for(const h of items){const source=findSource(s,h.sourceId);const key=source.occurrence+'|'+source.revision+'|'+source.stream;if(!groups.has(key))groups.set(key,{key,source,items:[]});groups.get(key).items.push(h)}return {kind:'groups',groups:[...groups.values()]}}
export function canPerform(s,id,action){const h=findCandidate(s,id),src=findSource(s,id);if(!h&&!src)return reject('Unknown identity');if(h){const cap=h.actionCapabilities[action];if(!cap||cap.allowed!==true)return reject(cap?.reason??'Action not supported');if(s.session.phase!=='ready'||s.session.resultGeneration!==s.session.generation||!s.session.rankedIds.includes(id))return reject('No current ready result binding');if(s.session.mode!=='local-semantic-mock'||!s.localAvailable)return reject('Current mock route unavailable');if(h.id==='H06'||findSource(s,h.sourceId)?.presence==='changed')return reject('Stale candidate binding');return {allowed:true,reason:null}}const cap=src.actionCapabilities[action];return cap?.allowed===true?{allowed:true,reason:null}:reject(cap?.reason??'Action not supported')}
const prefs=(s,changes)=>({...s,prefs:{...s.prefs,...changes}});
const session=(s,changes)=>({...s,session:{...s.session,...changes}});
const supported=(f,q)=>[f.session.query,f.session.effectiveQuery].includes(q.trim());
const routeAvailable=s=>s.session.mode==='local-semantic-mock'&&s.localAvailable;
function unavailable(s){return session(s,{phase:'unavailable'})}
function chooseCandidate(s,id){if(!s.session.rankedIds.includes(id)||!findCandidate(s,id))return s;const h=findCandidate(s,id);return {...session(s,{selectedId:id}),sourceSampleId:restoreSourceSample(s,h.sourceId),localSampleId:s.session.selectedId===id?s.localSampleId:defaultLocal(s,id),candidateSampleScope:s.session.selectedId===id?s.candidateSampleScope:defaultLocal(s,id)?'local':'source'}}
function chooseSource(s,id){if(!findSource(s,id))return s;return {...s,selectedSourceId:id,sourceSampleId:restoreSourceSample(s,id)}}
function selectSample(s,local,id){if(local)return {...s,localSampleId:id,candidateSampleScope:'local'};const x=sourceForContext(s);if(!x)return s;return {...s,sourceSampleId:id,sourceSampleById:{...s.sourceSampleById,[x.id]:id},candidateSampleScope:s.prefs.destination==='Library'?s.candidateSampleScope:'source'}}
function step(s,e){const local=e.scope==='local',list=local?localSamples(s):sourceSamples(s);if(!list.length||!Number.isFinite(e.delta))return s;const field=local?'localSampleId':'sourceSampleId';const i=list.findIndex(x=>x.id===s[field]);const next=Math.max(0,Math.min(list.length-1,Math.max(0,i)+Math.trunc(e.delta)));return selectSample(s,local,list[next].id)}
function refKey(r){const c=r.coordinate;return JSON.stringify([r.occurrence,r.revision,r.stream,c.pts,c.timebaseNumerator,c.timebaseDenominator,c.originPts])}
function save(s){const h=selected(s);if(s.prefs.destination==='Library'||!h||!canPerform(s,h.id,'save').allowed||relativeSeconds(h.coordinate)===null)return s;const source=findSource(s,h.sourceId);const r={candidateId:h.id,sourceId:source.id,occurrence:source.occurrence,revision:source.revision,stream:source.stream,coordinate:{...h.coordinate},query:s.session.query,effectiveQuery:s.session.effectiveQuery,generation:s.session.generation,rank:h.rank,synthetic:true};if(s.collection.some(x=>refKey(x)===refKey(r)))return s;return {...s,collection:[...s.collection,r]}}
export function reduce(s,e){if(!e||typeof e.type!=='string')return s;switch(e.type){
case 'NAVIGATE':{if(!DESTINATIONS.includes(e.destination))return s;const next=prefs(s,{destination:e.destination,focusMode:false});if(e.destination==='Library')return {...next,sourceSampleId:restoreSourceSample(s,s.selectedSourceId)};if(e.destination==='Discover')return {...next,sourceSampleId:restoreSourceSample(s,selected(s)?.sourceId)};return next}
case 'SELECT_WORKSPACE':return LAYOUTS.includes(e.layout)?prefs(s,{layout:e.layout,focusMode:false}):s;
case 'SET_FILTER':return typeof e.value==='string'?{...s,filter:e.value}:s;
case 'SET_DENSITY':return ['comfortable','compact'].includes(e.density)?prefs(s,{density:e.density}):s;
case 'SET_THEME':return ['system','light','dark'].includes(e.theme)?prefs(s,{theme:e.theme}):s;
case 'SET_DISPLAY':return ['cards','list'].includes(e.display)?prefs(s,{display:e.display}):s;
case 'SET_REDUCED_MOTION':return prefs(s,{reducedMotion:e.value===true});
case 'SET_FOCUS':return prefs(s,{focusMode:e.value===true&&s.prefs.destination==='Discover'&&s.prefs.layout==='Research'});
case 'TOGGLE_INSPECTOR':return prefs(s,{inspectorOpen:!s.prefs.inspectorOpen});
case 'GROUP_RESULTS':return prefs(s,{grouped:e.grouped===true});
case 'SELECT_ITEM':return findCandidate(s,e.id)?chooseCandidate(s,e.id):chooseSource(s,e.id);
case 'STEP_SAMPLE':return step(s,e);
case 'SELECT_SAMPLE':{const local=e.scope==='local',list=local?localSamples(s):sourceSamples(s);return list.some(x=>x.id===e.id)?selectSample(s,local,e.id):s}
case 'SAVE_SELECTION':return save(s);
case 'SET_MODE':{if(!MODES.includes(e.mode)||e.mode===s.session.mode)return s;const n=session(s,{mode:e.mode});return unavailable(n)}
case 'SET_MOCK_STATE':{if(typeof e.localAvailable!=='boolean')return s;const n={...s,localAvailable:e.localAvailable};return routeAvailable(n)?n:unavailable(n)}
case 'SUBMIT_QUERY':{if(typeof e.query!=='string'||!e.query.trim())return s;if(!routeAvailable(s))return unavailable(s);const query=e.query.trim(),n=Number(s.session.generation.slice(1))+1;return session(s,{query,effectiveQuery:supported(s.fixture,query)?s.fixture.session.effectiveQuery:null,generation:'G'+n,phase:'loading'})}
case 'APPLY_RESULT':{if(s.session.phase!=='loading'||e.generation!==s.session.generation||!routeAvailable(s)||!['ready','empty','error'].includes(e.outcome))return s;if(e.outcome==='error')return session(s,{phase:'error'});const ready=e.outcome==='ready'&&supported(s.fixture,s.session.query);const rankedIds=ready?[...s.fixture.session.rankedIds]:[];const selectedId=rankedIds.includes(s.session.selectedId)?s.session.selectedId:rankedIds[0]??null;const h=findCandidate(s,selectedId);return {...session(s,{phase:ready?'ready':'empty',rankedIds,selectedId,resultGeneration:s.session.generation,resultQuery:s.session.query,resultEffectiveQuery:s.session.effectiveQuery}),sourceSampleId:restoreSourceSample(s,h?.sourceId),localSampleId:s.session.selectedId===selectedId?s.localSampleId:defaultLocal(s,selectedId),candidateSampleScope:s.session.selectedId===selectedId?s.candidateSampleScope:defaultLocal(s,selectedId)?'local':'source'}}
default:return s}}
