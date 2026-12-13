import FieldHelp from '../education/FieldHelp';
import {useState,useRef,useEffect} from 'react';
import {FileText,Download} from 'lucide-react';
import {call} from '../../services/navigator';
import type {WalletState} from './AutopilotPanel';
import type {Workspace} from '../../types/navigator';
type Field={id:string;label:string;page:number;max_length:number};
type Inspection={digest:string;fields:Field[];pages:number};
// Only exact, role-specific field aliases for name data. Never copy applicant
// names into a generic host/guest field. All suggestions remain editable.
function suggest(field:Field,city:string,wallet:WalletState|null,workspace?:Workspace){
 const label=field.label.trim().toLowerCase().replace(/\s+/g,' ');
 const key=/^(nome del richiedente|nome richiedente|applicant given name|applicant first name)$/.test(label)?'given_name':/^(cognome del richiedente|cognome richiedente|applicant surname|applicant family name)$/.test(label)?'family_name':null;
 if(key&&workspace?.plan.goal!=='hospitality'){const f=wallet?.facts[key];if(f&&f.value.length<=field.max_length)return f.value}
 // This is a draft suggestion, not a confirmed role or residence address.
 if(/^(comune|municipality|city)$/.test(label)&&city&&city.length<=field.max_length)return city;
 return '';
}
export default function FormFiller({city,workspace}:{city:string;workspace?:Workspace}){
 const [file,setFile]=useState<File|null>(null),[consent,setConsent]=useState(false),[info,setInfo]=useState<Inspection|null>(null),[values,setValues]=useState<Record<string,string>>({}),[wallet,setWallet]=useState<WalletState|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[reviewed,setReviewed]=useState(false);const lock=useRef(false);
 useEffect(()=>{const c=new AbortController();call<WalletState>('/autopilot/wallet','GET',undefined,c.signal).then(setWallet).catch(()=>{});return()=>c.abort()},[workspace?.case.updated_at]);
 async function send(mode:'inspect'|'fill'|'package'){
  if(!file||!consent||lock.current)return;lock.current=true;setBusy(true);setError('');try{
   const data=new FormData();data.append('file',file);data.append('consent','true');if(mode!=='inspect'&&info)data.append('payload',JSON.stringify({digest:info.digest,values}));
   if(mode==='package'&&workspace)data.append('expected_updated_at',workspace.case.updated_at);
   const url=mode==='package'&&workspace?`/api/autopilot/${encodeURIComponent(workspace.case.id)}/package-form`:'/api/navigator/forms/'+mode;
   const r=await fetch(url,{method:'POST',headers:{'X-Pratica-Connect':'1'},body:data});if(!r.ok){const e=await r.json().catch(()=>null);throw Error(typeof e?.detail==='string'?e.detail:`Request failed (${r.status})`)}
   if(mode==='inspect'){const inspected:Inspection=await r.json();setInfo(inspected);setReviewed(false);const suggested:Record<string,string>={};for(const f of inspected.fields){const value=suggest(f,city,wallet,workspace);if(value)suggested[f.id]=value}setValues(suggested)}else{const u=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=u;a.download=mode==='package'?'pratica-preparation.zip':'pratica-draft.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000)}
  }catch(e){setError(e instanceof Error?e.message:'PDF processing failed.')}finally{lock.current=false;setBusy(false)}
 }
 return <section className="panel"><h2><FileText size={20}/> Prepare a fillable PDF</h2><p className="quiet">Upload a blank AcroForm. Pratica suggests matching known values; review every field before downloading. Scans, signatures and XFA are unsupported.</p><input type="file" accept="application/pdf,.pdf" disabled={busy} aria-label="Blank fillable PDF" onChange={e=>{setInfo(null);setValues({});setConsent(false);setReviewed(false);const f=e.target.files?.[0];if(f&&f.size>5*1024*1024){setFile(null);setError('PDF exceeds 5 MiB.');return}setError('');setFile(f||null)}}/><label className="check-row"><input type="checkbox" checked={consent} disabled={busy} onChange={e=>setConsent(e.target.checked)}/>This is a blank or synthetic form. I approve local server processing.</label><button className="btn primary" disabled={!file||!consent||busy} onClick={()=>send('inspect')}>{busy?'Working…':'Prepare fields'}</button>{info&&<div className="inset">{info.fields.length===0?<p>No empty text widgets found. Use document review for scanned forms.</p>:<><p>{info.fields.length} empty text fields · {info.pages} pages</p>{info.fields.map(f=><label className="line" key={f.id}>{f.label} <small> · page {f.page}</small><FieldHelp label={f.label}/><input maxLength={f.max_length} value={values[f.id]||''} disabled={busy} onChange={e=>{setValues(old=>({...old,[f.id]:e.target.value}));setReviewed(false)}}/>{suggest(f,city,wallet,workspace)&&values[f.id]===suggest(f,city,wallet,workspace)&&<small className="quiet">Suggested from existing information — verify the field role.</small>}</label>)}<label className="check-row"><input type="checkbox" checked={reviewed} disabled={busy} onChange={e=>setReviewed(e.target.checked)}/>I checked the proposed entries against this form.</label><div className="button-row"><button className="btn primary" disabled={busy||!consent||!reviewed||!Object.values(values).some(Boolean)} onClick={()=>send('fill')}><Download size={18}/>Download filled draft</button>{workspace&&<button className="btn secondary" disabled={busy||!consent||!reviewed||!Object.values(values).some(Boolean)} onClick={()=>send('package')}>Include draft in preparation ZIP</button>}</div><small className="quiet line">Check each entry and layout before using the draft. Pratica does not sign or submit it.</small></>}</div>}{error&&<p role="alert" className="error-text">{error}</p>}</section>
}
