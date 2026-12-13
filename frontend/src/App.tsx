import { BrowserRouter, Routes, Route, NavLink, Navigate, Link, useLocation, useParams } from 'react-router-dom';
import { Home, FolderOpen, Users, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';
import HomePage from './pages/HomePage';
import CasesPage from './pages/CasesPage';
import CaseDetailPage from './pages/CaseDetailPage';
import NavigatorPage from './pages/NavigatorPage';
import ProfessionalPage from './pages/ProfessionalPage';
import {getCase} from './services/api';
import './App.css';
import {LearningProvider} from './components/education/LearningPreferences';
import {RELEASE_VERSION,RELEASE_NAME,RELEASE_ID} from './release';
function CaseRoute(){const {caseId}=useParams(); const [kind,setKind]=useState<'loading'|'new'|'old'|'error'>('loading');useEffect(()=>{const c=new AbortController();setKind('loading');if(caseId)getCase(caseId,c.signal).then(x=>setKind(x.navigator_profile?'new':'old')).catch(()=>{if(!c.signal.aborted)setKind('error')});return()=>c.abort()},[caseId]);if(kind==='new')return <Navigate to={`/workspace/${caseId}`} replace/>;if(kind==='old')return <CaseDetailPage/>;return <main className="nav-main"><p role="status">{kind==='error'?'Case unavailable. Open your saved procedures.':'Opening your procedure…'}</p><Link to="/cases">My procedures</Link></main>}
export function Layout(){const location=useLocation();useEffect(()=>{window.scrollTo(0,0)},[location.pathname]);return <><header className="app-header"><div className="brand-group"><Link to="/" className="brand">pratica<span>.</span></Link><small className="app-release" title={RELEASE_ID}>v{RELEASE_VERSION} · {RELEASE_NAME}</small></div><nav aria-label="Main navigation"><NavLink to="/" end><Home size={18}/><span>Start</span></NavLink><NavLink to="/cases"><FolderOpen size={18}/><span>My procedures</span></NavLink><NavLink to="/professional"><Users size={18}/><span>Reviewer</span></NavLink></nav></header><div className="demo-notice"><ShieldCheck size={14}/> Demo · synthetic information and blank documents only.</div><Routes><Route path="/" element={<HomePage/>}/><Route path="/cases" element={<CasesPage/>}/><Route path="/cases/:caseId" element={<CaseRoute/>}/><Route path="/workspace/:caseId" element={<NavigatorPage/>}/><Route path="/professional" element={<ProfessionalPage/>}/><Route path="/navigator" element={<Navigate to="/" replace/>}/><Route path="/connect" element={<Navigate to="/professional" replace/>}/><Route path="*" element={<Navigate to="/" replace/>}/></Routes><footer className="app-footer">Preparation support, not official approval or legal advice.<div className="release-footer">Pratica {RELEASE_VERSION} · {RELEASE_ID}</div></footer></>}
export default function App(){return <BrowserRouter><LearningProvider><Layout/></LearningProvider></BrowserRouter>}
