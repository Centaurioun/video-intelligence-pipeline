import {fixture} from './fixture.mjs';
import {createState,reduce} from './state.mjs';
import {render} from './views.mjs';
const root=document.getElementById('app');
let state=createState(fixture);
let draft=state.session.query;
let notice='';
// Presentation-only UI state; never changes fixture authority.
let scenarioOpen=false;
const scrolls=new Map();
const scrollKey=(s,region)=>[s.prefs.destination,s.prefs.layout,s.prefs.display,s.prefs.focusMode,region].join('|');
function redraw(focusKey=null,selection=null){
  const active=document.activeElement;
  const key=focusKey||active?.dataset?.focusKey||null;
  const range=selection||(active?.tagName==='INPUT'?{start:active.selectionStart,end:active.selectionEnd}:null);
  document.documentElement.dataset.theme=state.prefs.theme;
  document.documentElement.dataset.reducedMotion=String(state.prefs.reducedMotion);
  render(root,state,{dispatch,queryDraft:draft,setQueryDraft:v=>{draft=v},notice,scenarioOpen,setScenarioOpen:v=>{scenarioOpen=v}});
  for(const n of root.querySelectorAll('[data-scroll-region]'))n.scrollTop=scrolls.get(scrollKey(state,n.dataset.scrollRegion))??0;
  if(key){const target=[...root.querySelectorAll('[data-focus-key]')].find(n=>n.dataset.focusKey===key&&!n.disabled);if(target){target.focus({preventScroll:true});if(range&&target.tagName==='INPUT'&&typeof target.setSelectionRange==='function')target.setSelectionRange(range.start,range.end)}else if(focusKey){root.querySelector('[data-focus-key="workspace-heading"]')?.focus({preventScroll:true})}}
}
function dispatch(event,opts={}){
  for(const n of root.querySelectorAll('[data-scroll-region]'))scrolls.set(scrollKey(state,n.dataset.scrollRegion),n.scrollTop);
  const before=state;state=reduce(state,event);notice='';
  if(event.type==='APPLY_RESULT'&&state===before)notice='Earlier or non-pending mock response ignored; current context retained.';
  if(event.type==='SAVE_SELECTION')notice=state.collection.length>before.collection.length?'Mock reference saved once in this session.':state.collection.length?'Reference already saved or action unavailable.':'Action unavailable; nothing saved.';
  if(event.type==='SUBMIT_QUERY'&&state.session.phase==='unavailable')notice='Selected mock search route unavailable. No fallback or submission.';
  if(event.type==='NAVIGATE')opts.focusKey=opts.focusKey||'workspace-heading';
  redraw(opts.focusKey,opts.selection);
}
redraw();
