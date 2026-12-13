import {normalizePhoto} from './photoCapture';
import {useRef,useState} from 'react';
import {ScanLine,ArrowRight,FileText,CheckCircle2,Camera} from 'lucide-react';
import {emptyAnswers,goals} from '../../types/navigator';
import type {Goal,Workspace} from '../../types/navigator';
import {call} from '../../services/navigator';

type Intake = {token:string;goal:Goal|'unknown';goal_evidence:string;goal_page:number;suggested_permit:string;permit_evidence:string;permit_page:number|null;suggested_problem:''|'legal'|'paperwork';problem_evidence:string;problem_page:number|null;title:string;summary:string;actions:{instruction:string;page:number;evidence:string;date_as_written:string}[];warnings:string[]};

export default function DocumentIntake({city,onReady,disabled}:{city:string;onReady:(w:Workspace)=>void;disabled:boolean}) {
    const [file,setFile]=useState<File|null>(null);
    const [consent,setConsent]=useState(false);
    const [draft,setDraft]=useState<Intake|null>(null);
    const [goal,setGoal]=useState<Goal|''>('');
    const [permit,setPermit]=useState(false);
    const [problem,setProblem]=useState(false);
    const [selected,setSelected]=useState<number[]>([]);
    const [reviewed,setReviewed]=useState(false);
    const [busy,setBusy]=useState(false);
    const [error,setError]=useState('');
    const lock=useRef(false);
    async function takePhoto(image:File|undefined){
        if(!image||lock.current||disabled)return;
        lock.current=true;setBusy(true);setError('');setConsent(false);setDraft(null);
        try{const photo=await normalizePhoto(image);if(photo.size>5*1024*1024)throw Error('Photo exceeds 5 MiB.');setFile(photo)}catch(e){setError(e instanceof Error?e.message:'Could not prepare the photo.')}finally{lock.current=false;setBusy(false)}
    }
    async function inspect(){
        if(!file||!consent||lock.current)return;
        lock.current=true;setBusy(true);setError('');setDraft(null);setReviewed(false);
        try{
            const body=new FormData();body.append('file',file);body.append('consent','true');
            const r=await fetch('/api/navigator/inbox/inspect',{method:'POST',headers:{'X-Pratica-Connect':'1'},body});
            const result=await r.json();if(!r.ok)throw Error(typeof result.detail==='string'?result.detail:'Unable to review document.');
            const d=result as Intake;setDraft(d);setGoal(d.goal==='unknown'?'':d.goal);setPermit(false);setProblem(false);setSelected([]);
        }catch(e){setError(e instanceof Error?e.message:'Unable to review document.')}finally{setBusy(false);lock.current=false;}
    }
    async function confirm(){
        if(!draft||!goal||!reviewed||lock.current)return;
        lock.current=true;setBusy(true);setError('');
        try{const w=await call<Workspace>('/navigator/inbox/confirm','POST',{token:draft.token,goal,answers:{...emptyAnswers,city:city.trim(),permit:goal==='residence_permit_renewal'&&permit?draft.suggested_permit:'',problem:problem?draft.suggested_problem:''},approved_actions:selected,reviewed:true});onReady(w)}catch(e){setError(e instanceof Error?e.message:'Unable to start workspace.')}finally{setBusy(false);lock.current=false;}
    }
    return <section className="panel intake-panel" aria-labelledby="intake-title">
        <div className="intake-heading"><div className="goal-icon"><ScanLine size={25}/></div><div><h2 id="intake-title">Have a letter or form?</h2><p className="quiet">Scan or upload a document to find your next actions. No prompt needed.</p></div></div>
        {!draft?<><label className="intake-upload"><FileText size={20}/><span>{file?file.name:'Choose a PDF (up to 5 MiB)'}</span><input aria-label="Choose administrative PDF" type="file" accept="application/pdf,.pdf" disabled={busy||disabled} onChange={e=>{setFile(e.target.files?.[0]??null);setConsent(false);setError('')}}/></label><div className="photo-capture-row"><label className="btn secondary photo-capture"><Camera size={19}/>Take a photo<input type="file" accept="image/*" capture="environment" aria-label="Photograph an administrative document" disabled={busy||disabled} onChange={e=>{const f=e.target.files?.[0];e.target.value='';void takePhoto(f)}}/></label><label className="btn secondary photo-capture">Choose photo<input type="file" accept="image/*" aria-label="Choose an administrative photo" disabled={busy||disabled} onChange={e=>{const f=e.target.files?.[0];e.target.value='';void takePhoto(f)}}/></label></div><label className="check-row"><input type="checkbox" checked={consent} disabled={!file||busy||disabled} onChange={e=>setConsent(e.target.checked)}/>This is a blank or synthetic document. I consent to Gemini processing it.</label><button className="btn primary" disabled={!file||!consent||busy||disabled} onClick={inspect}>{busy?'Reading the document…':'Find my next actions'}<ArrowRight size={17}/></button></>:<div className="stack">
        <div className="inset"><strong>{draft.title}</strong><p>{draft.summary}</p></div>
        <label className="line">Suggested procedure<select value={goal} disabled={busy} onChange={e=>{setGoal(e.target.value as Goal|'');setPermit(false);setReviewed(false);setSelected([])}}><option value="">No supported route selected</option>{goals.map(g=><option key={g.id} value={g.id}>{g.title}</option>)}</select></label>
        {draft.goal==='unknown'?<p className="quiet">The AI could not identify a supported procedure. Use this review independently, or choose a route only if appropriate.</p>:<small className="quiet">Page {draft.goal_page}: {draft.goal_evidence}</small>}
        {goal==='residence_permit_renewal'&&draft.suggested_permit&&<label className="check-row"><input type="checkbox" disabled={busy} checked={permit} onChange={e=>{setPermit(e.target.checked);setReviewed(false)}}/>Confirm {draft.suggested_permit} permit (page {draft.permit_page}: {draft.permit_evidence})</label>}
        {draft.suggested_problem&&<label className="check-row"><input type="checkbox" disabled={busy} checked={problem} onChange={e=>{setProblem(e.target.checked);setReviewed(false)}}/>Show {draft.suggested_problem==='legal'?'qualified legal':'administrative'} help — page {draft.problem_page}: {draft.problem_evidence}</label>}
        {draft.actions.length>0&&<div><h3>Actions found in the document</h3><p className="quiet">Select only requests you checked against the original.</p>{draft.actions.map((a,i)=><div className="document-row" key={i}><label className="check-row"><input type="checkbox" disabled={busy} checked={selected.includes(i)} onChange={e=>{setSelected(old=>e.target.checked?[...old,i]:old.filter(x=>x!==i));setReviewed(false)}}/><strong>{a.instruction}</strong></label><small className="quiet">Page {a.page}: {a.evidence}</small>{a.date_as_written&&<p>Date as written: {a.date_as_written} (not a calculated deadline)</p>}</div>)}</div>}
        {draft.warnings.length>0&&<details><summary>Uncertainties</summary>{draft.warnings.map((w,i)=><p key={i}>{w}</p>)}</details>}
        <label className="check-row"><input type="checkbox" checked={reviewed} disabled={busy} onChange={e=>setReviewed(e.target.checked)}/>I reviewed the selected procedure and actions against the original.</label>
        <button className="btn primary" disabled={!goal||!reviewed||busy||disabled} onClick={confirm}><CheckCircle2 size={17}/>{busy?'Preparing…':'Open my action-ready workspace'}</button>
        <button className="text-button" disabled={busy} onClick={()=>{setDraft(null);setFile(null);setConsent(false);setError('')}}>Choose another document</button>
        </div>}
        {error&&<p className="error-text" role="alert">{error}</p>}
    </section>
}
