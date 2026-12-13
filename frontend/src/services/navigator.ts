import type { Answers, Goal, Workspace, Places, Consultation, Preview, Simulation } from '../types/navigator';
export async function call<T>(path:string,method='GET',body?:unknown,signal?:AbortSignal):Promise<T>{
  const r=await fetch('/api'+path,{method,signal,headers:{'X-Pratica-Connect':'1',...(body===undefined?{}:{'Content-Type':'application/json'})},...(body===undefined?{}:{body:JSON.stringify(body)})});
  if(!r.ok){const e=await r.json().catch(()=>null);throw Error(typeof e?.detail==='string'?e.detail:`Request failed (${r.status})`)}
  return r.json() as Promise<T>;
}
export const startWorkspace=(goal:Goal,answers:Answers)=>call<Workspace>('/navigator/workspaces','POST',{goal,answers});
export const readWorkspace=(id:string,signal?:AbortSignal)=>call<Workspace>(`/navigator/workspaces/${encodeURIComponent(id)}`,'GET',undefined,signal);
export const patchWorkspace=(w:Workspace,change:{answers?:Answers;step_id?:string;document_id?:string;proposal_id?:string;evidence_proposal_id?:string;checked?:boolean})=>call<Workspace>(`/navigator/workspaces/${encodeURIComponent(w.case.id)}`,'PATCH',{expected_updated_at:w.case.updated_at,...change});
export const cityPlaces=(city:string,category:string,signal?:AbortSignal)=>call<Places>(`/connect/places?${new URLSearchParams({city,category})}`,'GET',undefined,signal);
export const nearbyPlaces=(category:string,lat:number,lon:number)=>call<Places>('/navigator/nearby','POST',{category,lat:Math.round(lat*1000)/1000,lon:Math.round(lon*1000)/1000,consent:true});
export const listConsultations=(role:'personal'|'professional',signal?:AbortSignal)=>call<Consultation[]>(`/connect/consultations?role=${role}`,'GET',undefined,signal);
export const previewCase=(id:string)=>call<Preview>(`/connect/cases/${encodeURIComponent(id)}/preview`);
export const createConsultation=(data:unknown)=>call<{consultation:Consultation;invite_token:string}>('/connect/consultations','POST',data);
export const claimConsultation=(token:string)=>call<Consultation>('/connect/claim','POST',{token});
export const actConsultation=(id:string,action:string,review='')=>call<Consultation>(`/connect/consultations/${id}/action`,'POST',{action,review});

export const simulateRoute=(w:Workspace,answers:Answers)=>call<Simulation>(`/navigator/workspaces/${encodeURIComponent(w.case.id)}/simulate`,'POST',{expected_updated_at:w.case.updated_at,answers});

export const openRelatedHospitality=(w:Workspace)=>call<{workspace:Workspace;related_case_id:string}>(`/navigator/workspaces/${encodeURIComponent(w.case.id)}/related-hospitality`,'POST',{expected_updated_at:w.case.updated_at});
