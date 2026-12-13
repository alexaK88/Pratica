import {useEffect,useRef,useState} from 'react';
import {BookOpen,Lightbulb,ExternalLink,Languages,ChevronDown} from 'lucide-react';
import type {Workspace} from '../../types/navigator';
import type {LearningLanguage,LearningNote,LearningTerm,LearningTranslation} from '../../types/education';
import {useLearning} from './LearningPreferences';
import {call} from '../../services/navigator';
const languages:{id:LearningLanguage;label:string}[]=[{id:'it',label:'Italiano'},{id:'es',label:'Español'},{id:'fr',label:'Français'},{id:'uk',label:'Українська'},{id:'ru',label:'Русский'},{id:'ar',label:'العربية'},{id:'de',label:'Deutsch'}];
function Source({source}:{source:NonNullable<LearningTerm['source']>}){return <a className="learning-source" href={source.url} target="_blank" rel="noopener noreferrer">{source.label}<ExternalLink size={12}/></a>}
function Vocabulary({term}:{term:LearningTerm}){return <div className="learning-term"><dt>{term.term}</dt><dd>{term.meaning}{term.source&&<Source source={term.source}/>}</dd></div>}
function Details({w,note,kind,targetId}:{w:Workspace;note:LearningNote;kind:'node'|'service';targetId:string}){
 const {depth}=useLearning();const [language,setLanguage]=useState<LearningLanguage>('it');const [result,setResult]=useState<LearningTranslation|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');const request=useRef<AbortController|null>(null);const cache=useRef<Partial<Record<LearningLanguage,LearningTranslation>>>({});
 useEffect(()=>()=>request.current?.abort(),[]);
 async function translate(){if(busy)return;setError('');if(cache.current[language]){setResult(cache.current[language]!);return}const c=new AbortController();request.current=c;setBusy(true);setResult(null);try{const data=await call<LearningTranslation>(`/navigator/workspaces/${encodeURIComponent(w.case.id)}/learn`,'POST',{kind,target_id:targetId,language,consent:true},c.signal);if(!c.signal.aborted){cache.current[language]=data;setResult(data)}}catch(e){if(!c.signal.aborted)setError(e instanceof Error?e.message:'Translation unavailable.')}finally{if(!c.signal.aborted)setBusy(false)}}
 const names=(ids:string[])=>ids.map(id=>w.compiler.nodes.find(n=>n.id===id)?.title).filter(Boolean).join(' · ');
 const vocabulary=note.terms.map(k=>w.learning?.glossary[k]).filter((t):t is LearningTerm=>Boolean(t));
 return <div className="learning-action">
  {depth!=='quick'&&<p className="learning-why"><Lightbulb size={16}/><span>{note.why}</span></p>}
  <details key={depth} open={depth==='learn'} className="learning-disclosure"><summary><BookOpen size={16}/><span>{kind==='service'?'Understand this service':'Why this step?'}</span><ChevronDown className="learning-chevron" size={15}/></summary><div className="learning-content">
   {depth==='quick'&&<p>{note.why}</p>}
   {note.factors.length>0&&<div className="learning-factor"><strong>Based on your answers</strong><p>{note.factors.join(' · ')}</p></div>}
   {note.waiting.length>0&&<div className="learning-factor"><strong>Waiting for</strong><p>{names(note.waiting)}</p></div>}
   {note.unlocks.length>0&&<div className="learning-factor"><strong>Helps unblock</strong><p>{names(note.unlocks)}</p><small>These are dependencies in your preparation route, not a legal eligibility decision.</small></div>}
   <div className="learning-caution"><strong>Avoid this mistake</strong><p>{note.avoid}</p></div>
   {vocabulary.length>0&&<dl className="learning-vocabulary">{vocabulary.map(term=><Vocabulary key={term.term} term={term}/>)}</dl>}
   {note.sources.length>0&&<div className="learning-references"><strong>Related official instructions</strong>{note.sources.map(s=><Source key={s.url} source={s}/>)}</div>}
   <small className="learning-limit">{w.learning?.source_status}</small>
   <details className="learning-language"><summary><Languages size={16}/> Explain in another language</summary><p className="quiet">Sends only the two curated explanatory sentences to Gemini, not your case details or documents. The original remains above.</p><div className="learning-translate-row"><select aria-label="Explanation language" value={language} disabled={busy} onChange={e=>{setLanguage(e.target.value as LearningLanguage);setResult(null);setError('')}}>{languages.map(l=><option key={l.id} value={l.id}>{l.label}</option>)}</select><button type="button" className="btn secondary" disabled={busy} onClick={()=>void translate()}>{busy?'Translating…':'Translate explanation'}</button></div>{result&&<div className="learning-translation" lang={result.language} dir={result.language==='ar'?'rtl':'ltr'}><p>{result.translation.why}</p><p>{result.translation.avoid}</p></div>}{result&&<small>{result.notice}</small>}{error&&<p role="alert" className="error-text">{error}</p>}</details>
  </div></details>
 </div>
}
export default function ExplainAction({w,targetId,kind='node'}:{w:Workspace;targetId:string;kind?:'node'|'service'}){const note=(kind==='node'?w.learning?.nodes:w.learning?.services)?.[targetId];if(!note)return null;return <Details key={`${w.case.id}:${kind}:${targetId}:${note.why}:${note.avoid}`} w={w} note={note} kind={kind} targetId={targetId}/>}
export function RouteGlossary({w}:{w:Workspace}){const terms=Object.values(w.learning?.glossary||{});if(!terms.length)return null;return <details className="panel learning-glossary"><summary><BookOpen size={19}/> Understand the words in your route <span className="quiet">{terms.length} terms</span><ChevronDown size={16}/></summary><p className="quiet">Italian administrative terms relevant to the current route. No lesson or quiz is required.</p><dl className="learning-vocabulary">{terms.map(t=><Vocabulary key={t.term} term={t}/>)}</dl></details>}
