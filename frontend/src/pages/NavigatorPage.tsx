import ExplainAction, {RouteGlossary} from '../components/education/ExplainAction';
import LearningPreferences from '../components/education/LearningPreferences';
import JourneyPanel from '../components/navigator/JourneyPanel';
import {useEffect, useRef, useState} from 'react';
import {Link, useLocation, useParams, useNavigate} from 'react-router-dom';
import {
    ArrowRight,
    CheckCircle2,
    MapPin,
    FileText,
    Users,
    ChevronDown,
    AlertCircle,
    Download,
    Copy,
    ExternalLink,
    Navigation,
    Mail,
    Printer
} from 'lucide-react';
import type {Answers, Workspace, Service, Places, Step, Consultation, Preview} from '../types/navigator';
import {
    readWorkspace,
    patchWorkspace,
    cityPlaces,
    nearbyPlaces,
    previewCase,
    createConsultation,
    listConsultations,
    actConsultation,
    call,
    openRelatedHospitality
} from '../services/navigator';
import {analyzeDocument} from '../services/api';
import DocumentPanel from '../components/cases/DocumentPanel';
import FormFiller from '../components/navigator/FormFiller';
import PreparationEngine from '../components/navigator/PreparationEngine';
import AutopilotPanel from '../components/navigator/AutopilotPanel';
import type {CorrespondenceDraft} from '../types/correspondence';

function download(name: string, text: string) {
    const url = URL.createObjectURL(new Blob([text], {type: 'text/plain;charset=utf-8'}));
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000)
}

const external = (href: string, label: string, primary = false) => <a
    className={primary ? 'btn primary' : 'btn secondary'} href={href} target="_blank"
    rel="noopener noreferrer">{label}<ExternalLink size={15}/></a>;

function brief(w: Workspace) {
    return `${w.plan.title}\nMunicipality: ${w.plan.city || 'Not specified'}\n\nPREPARATION STEPS\n${w.plan.steps.map(s => `${w.case.navigator_profile.reviewed_steps.includes(s.id) ? '[reviewed]' : '[open]'} ${s.title}\n${s.detail}\n${s.action?.url || 'Uploaded document — verify original'}`).join('\n\n')}\n\nDOCUMENTS (user-reported availability)\n${w.plan.documents.map(d => `${w.case.navigator_profile.available_documents.includes(d.id) ? '[available]' : '[missing / unknown]'} ${d.title}\n${d.detail}`).join('\n')}\n\nUNRESOLVED\n${w.plan.warnings.join('\n')}\n\nPreparation only; not a legal determination.`
}

const liveCategories = new Set(['post', 'questura', 'registry', 'lawyer', 'community']);

function PlaceCard({w, service, city, location}: {
    w: Workspace;
    service: Service;
    city: string;
    location: { lat: number; lon: number } | null
}) {
    const [result, setResult] = useState<Places | null>(null);
    const [loading, setLoading] = useState(false);
    const key = location ? `${location.lat},${location.lon}` : city;
    useEffect(() => {
        let active = true;
        const c = new AbortController();
        setResult(null);
        if (!liveCategories.has(service.id)) return;
        setLoading(true);
        const work = location ? nearbyPlaces(service.id, location.lat, location.lon) : cityPlaces(city, service.id, c.signal);
        work.then(r => {
            if (active) setResult(r)
        }).catch(() => {
            if (active) setResult({status: 'unavailable', places: [], message: 'Use the map search below.'})
        }).finally(() => {
            if (active) setLoading(false)
        });
        return () => {
            active = false;
            c.abort()
        }
    }, [key, service.id, city]);
    const places = result?.places.length ? result.places : service.local_listings;
    return <article className="service-card"><h3>{service.title}</h3><p className="quiet">{service.note}</p>{loading &&
        <p className="quiet" role="status">Finding mapped candidates…</p>}{places.slice(0, 3).map((p, i) => <div
        className="place-row" key={p.name + i}><strong>{p.name}</strong>{p.distance_km != null &&
        <span className="quiet">{p.distance_km} km straight-line</span>}<p>{p.address}</p>{p.note &&
        <small className="quiet">{p.note}</small>}
        <div className="button-row">{external(p.directions_url, 'Directions')}{p.source_url &&
            <a href={p.source_url} target="_blank" rel="noopener noreferrer">Source</a>}</div>
    </div>)}{result?.places.length ? <small className="quiet">{result.message}</small> : null}
        <div
            className="button-row">{external(service.search_url, 'Find on map', !places.length)}{external(service.nearby_url, 'Near me')}{service.official_url && external(service.official_url, 'Official directory')}</div>
        <ExplainAction w={w} kind="service" targetId={service.id}/></article>
}

function ConsultationPanel({w}: { w: Workspace }) {
    const [items, setItems] = useState<Consultation[]>([]);
    const [preview, setPreview] = useState<Preview | null>(null);
    const [consent, setConsent] = useState(false);
    const [includeTasks, setIncludeTasks] = useState(true);
    const [includeNotes, setIncludeNotes] = useState(false);
    const [token, setToken] = useState('');
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const provider = w.case.navigator_profile.answers.problem === 'legal' ? 'demo-law' : w.case.navigator_profile.answers.problem === 'language' ? 'demo-community' : 'demo-adviser';
    const question = `Please review the outstanding preparation requirements for ${w.plan.title.toLowerCase()}${w.plan.city ? ' in ' + w.plan.city : ''}.`;

    async function reload() {
        setItems((await listConsultations('personal')).filter(x => x.case_id === w.case.id))
    }

    useEffect(() => {
        void reload().catch(e => setError(e.message))
    }, [w.case.id]);

    async function run(fn: () => Promise<void>) {
        setBusy(true);
        setError('');
        try {
            await fn()
        } catch (e) {
            setError(e instanceof Error ? e.message : 'Request failed')
        } finally {
            setBusy(false)
        }
    }

    return <div className="panel"><h3>Share a case with a reviewer</h3><p className="quiet">Demo reviewer only. Share a
        limited snapshot, not original documents. For a real provider, download your handover and contact them
        directly.</p>
        <div className="button-row">
            <button className="btn secondary" onClick={() => download('pratica-handover.txt', brief(w))}><Download
                size={17}/>Download handover
            </button>
            <button className="btn secondary" disabled={busy} onClick={() => run(async () => {
                setPreview(await previewCase(w.case.id));
                setConsent(false)
            })}>Preview shared case
            </button>
        </div>
        {preview &&
            <div className="inset"><strong>{preview.procedure.replaceAll('_', ' ')} · {preview.municipality}</strong>
                <p>{question}</p><label className="check-row"><input type="checkbox" checked={includeTasks}
                                                                     onChange={e => {
                                                                         setIncludeTasks(e.target.checked);
                                                                         setConsent(false)
                                                                     }}/>Include task titles and
                    status</label>{includeTasks && preview.tasks.map(t => <small className="line"
                                                                                 key={t.title}>{t.title} · {t.status}</small>)}<label
                    className="check-row"><input type="checkbox" checked={includeNotes} onChange={e => {
                    setIncludeNotes(e.target.checked);
                    setConsent(false)
                }}/>Include unresolved notes</label>{includeNotes && preview.notes.map(n => <small className="line"
                                                                                                   key={n}>{n}</small>)}<label
                    className="check-row"><input type="checkbox" checked={consent}
                                                 onChange={e => setConsent(e.target.checked)}/>I approve sharing these
                    selected synthetic details.</label>
                <button className="btn primary" disabled={!consent || busy} onClick={() => run(async () => {
                    const r = await createConsultation({
                        case_id: w.case.id,
                        provider_id: provider,
                        question,
                        include_tasks: includeTasks,
                        include_notes: includeNotes,
                        consent: true,
                        preview_version: preview.preview_version
                    });
                    setToken(r.invite_token);
                    setPreview(null);
                    await reload()
                })}>Create one-time invitation
                </button>
            </div>}{token &&
            <div className="inset"><p>Send this token to the intended demo reviewer. It expires in 24 hours.</p><input
                readOnly value={token} aria-label="Invitation token" onFocus={e => e.target.select()}/>
                <button className="btn secondary"
                        onClick={() => navigator.clipboard.writeText(token).catch(() => setError('Select and copy the token manually.'))}>Copy
                    invitation
                </button>
            </div>}
        <button className="text-button" disabled={busy} onClick={() => run(reload)}>Refresh reviews</button>
        {items.map(c => <div key={c.id} className="inset"><strong>{c.status}</strong>{c.review &&
            <p>{c.review}</p>}{c.status !== 'revoked' &&
            <button className="btn secondary" disabled={busy} onClick={() => run(async () => {
                await actConsultation(c.id, 'revoke');
                await reload()
            })}>Revoke access</button>}</div>)}{error && <p className="error-text" role="alert">{error}</p>}</div>
}

function MessagePanel({w}: { w: Workspace }) {
    const [draft, setDraft] = useState<string | null>(null);
    const [subject, setSubject] = useState<string | null>(null);
    const [consent, setConsent] = useState(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const italian = w.plan.goal === 'hospitality' ? 'dichiarazione di ospitalità' : w.plan.goal === 'residence_change' ? 'iscrizione anagrafica o cambio di residenza' : 'rinnovo del permesso di soggiorno';
    const template = `Gentili Signore e Signori,\n\nvorrei chiedere conferma della documentazione necessaria e delle modalità di presentazione della pratica relativa a ${italian}${w.plan.city ? ' nel Comune di ' + w.plan.city : ''}. Potreste indicarmi l’ufficio competente e se è necessario un appuntamento?\n\nRingrazio per la disponibilità.\nCordiali saluti,\n[Nome e cognome]`;
    const text = draft ?? template;
    return <details className="panel">
        <summary><Mail size={19}/> Ready-to-use Italian enquiry</summary>
        <p className="quiet">Edit and send it yourself to the appropriate authority. No message is sent
            automatically.</p><label className="line">Subject<input
        value={subject ?? `Richiesta informazioni — ${italian}`}
        onChange={e => setSubject(e.target.value)}/></label><textarea rows={7} value={text}
                                                                      onChange={e => setDraft(e.target.value)}
                                                                      aria-label="Italian message"/>
        <div className="button-row">
            <button className="btn secondary"
                    onClick={() => navigator.clipboard.writeText((subject ?? `Richiesta informazioni — ${italian}`) + '\n\n' + text).catch(() => setError('Select the draft and copy manually.'))}>
                <Copy size={16}/>Copy
            </button>
            <button className="btn secondary"
                    onClick={() => download('pratica-email.txt', (subject ?? `Richiesta informazioni — ${italian}`) + '\n\n' + text)}>Download
            </button>
        </div>
        <label className="check-row"><input type="checkbox" checked={consent}
                                            onChange={e => setConsent(e.target.checked)}/>Allow Gemini to personalize
            the draft using this synthetic case.</label>
        <button className="btn secondary" disabled={!consent || busy} onClick={async () => {
            setBusy(true);
            setError('');
            try {
                const r = await call<CorrespondenceDraft>(`/cases/${w.case.id}/correspondence`, 'POST', {
                    objective: 'clarify_procedure',
                    additional_context: 'Prepare concise questions about unresolved requirements only.',
                    consent: true
                });
                setDraft(r.body);
                setSubject(r.subject)
            } catch (e) {
                setError(e instanceof Error ? e.message : 'AI unavailable')
            } finally {
                setBusy(false)
            }
        }}>{busy ? 'Preparing…' : 'Personalize with AI'}</button>
        {error && <p className="error-text">{error}</p>}</details>
}

export default function NavigatorPage() {
    const {caseId} = useParams();
    const navigate = useNavigate();
    const location = useLocation();
    const initial = (location.state as { workspace?: Workspace } | null)?.workspace;
    const [w, setW] = useState<Workspace | null>(initial && initial.case.id === caseId ? initial : null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const lock = useRef(false);
    const [city, setCity] = useState(initial?.plan.city || '');
    const [tab, setTab] = useState<'route' | 'documents' | 'places' | 'help'>('route');
    const [gps, setGps] = useState<{ lat: number; lon: number } | null>(null);
    const [geoError, setGeoError] = useState('');
    useEffect(() => {
        const controller = new AbortController();
        setGps(null);
        setGeoError('');
        setError('');
        setTab('route');
        if (caseId) readWorkspace(caseId, controller.signal).then(r => {
            setW(r);
            setCity(r.plan.city)
        }).catch(e => {
            if (!controller.signal.aborted) setError(e.message)
        });
        return () => controller.abort()
    }, [caseId]);

    async function change(change: Parameters<typeof patchWorkspace>[1]) {
        if (!w || lock.current) return;
        lock.current = true;
        setBusy(true);
        setError('');
        try {
            setW(await patchWorkspace(w, change))
        } catch (e) {
            setError(e instanceof Error ? e.message : 'Unable to update');
            if (caseId) readWorkspace(caseId).then(r => {
                setW(r);
                setCity(r.plan.city)
            }).catch(() => {
            })
        } finally {
            lock.current = false;
            setBusy(false)
        }
    }

    if (!w || w.case.id !== caseId) return <main className="nav-main"><p
        role="status">{error || 'Preparing your route…'}</p><Link to="/">Start again</Link></main>;
    const workspace = w;
    const workspaceId = w.case.id;
    const p = w.plan;
    const profile = w.case.navigator_profile;
    const a = profile.answers;
    const reviewed = profile.reviewed_steps;
    const next = w.compiler?.ready_ids.map(id => w.compiler.nodes.find(n => n.id === id)).find(n => n?.service);
    const unanswered = p.questions.find(q => !w.compiler?.ready_ids.slice(0, 3).includes('question:' + q.id));
    const helpIds = ['lawyer', 'patronato', 'university', 'community', 'translation'];
    const placeList = p.services.filter(s => !helpIds.includes(s.id));
    const helpList = p.services.filter(s => helpIds.includes(s.id));
    const answer = (key: keyof Answers, value: string) => change({answers: {...a, [key]: value}});

    function stepCard(s: Step, primary = false) {
        const proposal = p.document_proposals.find(d => d.id === s.id);
        return <div className={primary ? 'next-card' : 'route-row'} key={s.id}>
            <div className="step-title"><span className="step-icon">{reviewed.includes(s.id) ?
                <CheckCircle2 size={21}/> : <ArrowRight size={21}/>}</span>
                <div><small>{s.actor === 'Host' ? 'Host must act' : 'Your action'}</small><h3>{s.title}</h3></div>
            </div>
            <p>{s.detail}</p>
            <div className="button-row">{s.action ? external(s.action.url, s.action.label, primary) :
                <button className="btn secondary" onClick={() => setTab('documents')}>Review document
                    request</button>}{proposal?.reminder_date &&
                <a className="btn secondary" download="pratica-reminder.ics"
                   href={`/api/navigator/workspaces/${encodeURIComponent(workspaceId)}/reminders/${encodeURIComponent(proposal.id)}`}><Download
                    size={15}/>Calendar reminder · {proposal.reminder_date}</a>}{s.service &&
                <button className="btn secondary" onClick={() => setTab('places')}><MapPin size={15}/>Find places
                </button>}</div>
            <label className="check-row"><input disabled={busy} type="checkbox" checked={reviewed.includes(s.id)}
                                                onChange={e => change({step_id: s.id, checked: e.target.checked})}/>I
                reviewed / addressed this step</label><ExplainAction w={workspace} targetId={'step:' + s.id}/></div>
    }

    return <main className="nav-main workspace"><Link className="back-link" to="/cases">← My procedures</Link>
        <div className="workspace-head">
            <div>
                <div className="eyebrow">YOUR ROUTE · {p.city || 'ITALY'}</div>
                <h1>{p.title}</h1><p>{p.summary}</p></div>
        </div>
        <div className="progress-wrap">
            <div className="progress-label">
                <span>{reviewed.length} of {p.steps.length} steps marked reviewed</span><strong>{profile.available_documents.length}/{p.documents.length} documents
                marked available</strong></div>
            <progress value={reviewed.length} max={Math.max(1, p.steps.length)}/>
        </div>
        {p.warnings.length > 0 && <div className="warning"><AlertCircle size={21}/>
            <div>{p.warnings.map(x => <p key={x}>{x}</p>)}</div>
        </div>}{error && <p role="alert" className="error-text">{error}</p>}
        <nav className="workspace-tabs" aria-label="Workspace sections">{([{
            id: 'route',
            title: 'Next steps',
            Icon: ArrowRight
        }, {id: 'documents', title: 'Documents', Icon: FileText}, {
            id: 'places',
            title: 'Places',
            Icon: MapPin
        }, {id: 'help', title: 'Get help', Icon: Users}] as const).map(({id, title, Icon}) => <button key={id}
                                                                                                      className={tab === id ? 'selected' : ''}
                                                                                                      onClick={() => setTab(id)}
                                                                                                      aria-pressed={tab === id}>
            <Icon size={19}/>{title}</button>)}</nav>
        <LearningPreferences/>
        {tab === 'route' && <div className="workspace-grid">
            <div className="stack"><AutopilotPanel key={workspaceId} w={w} disabled={busy} onUpdated={updated => {
                setW(updated);
                setCity(updated.plan.city);
                setGps(null)
            }}/><PreparationEngine w={w} busy={busy} change={change} onPlaces={() => setTab('places')}
                                   onDocuments={() => setTab('documents')} onRelated={async () => {
                if (lock.current) return;
                lock.current = true;
                setBusy(true);
                setError('');
                try {
                    const r = await openRelatedHospitality(w);
                    setW(r.workspace);
                    navigate(`/workspace/${r.related_case_id}`);
                    setTab('route')
                } catch (e) {
                    setError(e instanceof Error ? e.message : 'Could not create linked workspace.')
                } finally {
                    lock.current = false;
                    setBusy(false)
                }
            }}/>{helpList.length > 0 &&
                <section className="panel route-support"><h3><Users size={18}/> Recommended human support</h3><p
                    className="quiet">{helpList.map(x => x.title).join(' · ')}</p>
                    <div className="button-row">{external(helpList[0].search_url, 'Find relevant help nearby')}
                        <button className="btn secondary" onClick={() => setTab('help')}>Prepare handover</button>
                    </div>
                </section>}{next?.service && p.city && p.services.find(s => s.id === next.service) &&
                <PlaceCard w={w} service={p.services.find(s => s.id === next.service)!} city={p.city} location={gps}/>}
                <details className="panel">
                    <summary>Full preparation route <ChevronDown size={18}/></summary>
                    {p.steps.map(s => stepCard(s))}</details>
                <MessagePanel w={w}/></div>
            <aside className="stack">
                <section className="panel"><h2>Make it specific to you</h2><p className="quiet">Optional answers refine
                    only the relevant steps.</p>{unanswered &&
                    <div className="quick-question"><strong>{unanswered.title}</strong>{unanswered.options.map(o =>
                        <button key={o.value} className="answer-button" disabled={busy}
                                onClick={() => answer(unanswered.id, o.value)}>{o.label}<ArrowRight size={15}/>
                        </button>)}</div>}
                    <details open={!p.city}>
                        <summary><MapPin size={18}/> Municipality</summary>
                        <form onSubmit={e => {
                            e.preventDefault();
                            setGps(null);
                            void answer('city', city.trim())
                        }} className="city-form"><input aria-label="Municipality" placeholder="e.g. Pavia"
                                                        maxLength={80} value={city}
                                                        onChange={e => setCity(e.target.value)}/>
                            <button className="btn primary" disabled={busy}>Set</button>
                        </form>
                    </details>
                    <details>
                        <summary>Change previous answers</summary>
                        {(p.goal === 'residence_permit_renewal' ? [['permit', 'Permit category', [['', 'Not specified'], ['student', 'Study'], ['work', 'Work'], ['family', 'Family'], ['other', 'Other / unsure']]], ['housing', 'Accommodation', [['', 'Not specified'], ['rent', 'Rental contract'], ['hosted', 'Hosted'], ['unresolved', 'Unresolved']]]] : p.goal === 'hospitality' ? [['guest', 'Guest', [['', 'Not specified'], ['non_eu', 'Non-EU / stateless'], ['eu', 'EU'], ['unsure', 'Unsure']]]] : [['registration', 'Already registered in Italy', [['', 'Not specified'], ['yes', 'Yes'], ['no', 'No'], ['unsure', 'Unsure']]]]).map(raw => {
                            const [key, label, opts] = raw as [keyof Answers, string, string[][]];
                            return <label className="line" key={key}>{label}<select disabled={busy} value={a[key]}
                                                                                    onChange={e => answer(key, e.target.value)}>{opts.map(([v, l]) =>
                                <option key={v} value={v}>{l}</option>)}</select></label>
                        })}</details>
                    <label className="check-row"><input disabled={busy} type="checkbox" checked={a.copies === 'yes'}
                                                        onChange={e => answer('copies', e.target.checked ? 'yes' : 'no')}/>I
                        need to print or photocopy documents</label></section>
                <section className="panel"><h3>Everything you need</h3>
                    <button className="shortcut" onClick={() => setTab('documents')}><FileText
                        size={21}/><span>{p.documents.length} document categories</span><ArrowRight size={17}/></button>
                    <button className="shortcut" onClick={() => setTab('places')}><MapPin size={21}/><span>Plan errands & find relevant places</span><ArrowRight
                        size={17}/></button>
                    <button className="shortcut" onClick={() => setTab('help')}><Users size={21}/><span>Get human assistance</span><ArrowRight
                        size={17}/></button>
                </section>
            </aside>
        </div>}
        {tab === 'documents' && <div className="stack">
            <section className="panel">
                <div className="section-heading"><h2>Prepare your documents</h2>
                    <button className="btn secondary" onClick={() => download('pratica-documents.txt', brief(w))}>
                        <Printer size={16}/>Download list
                    </button>
                </div>
                <p className="quiet">Mark availability, not official acceptance.</p>{p.documents.length === 0 &&
                <p>No specific documents can be recommended until applicability is clarified.</p>}{p.documents.map(d =>
                <div className="document-row" key={d.id}><label className="check-row"><input disabled={busy}
                                                                                             type="checkbox"
                                                                                             checked={profile.available_documents.includes(d.id)}
                                                                                             onChange={e => change({
                                                                                                 document_id: d.id,
                                                                                                 checked: e.target.checked
                                                                                             })}/><strong>{d.title}</strong></label>
                    <p>{d.detail}</p>{d.source &&
                        <a href={d.source} target="_blank" rel="noopener noreferrer">Official instructions
                            ↗</a>}<ExplainAction w={w} targetId={'evidence:' + d.id}/></div>)}
                <button className="btn secondary" onClick={() => {
                    void answer('copies', 'yes');
                    setTab('places')
                }} disabled={busy}><MapPin size={16}/>Find printing and copies
                </button>
            </section>
            {p.evidence_proposals.length > 0 &&
                <section className="panel"><h2>Matches found in uploaded documents</h2><p className="quiet">Review
                    against the original. This records candidate evidence, not official
                    acceptance.</p>{p.evidence_proposals.map(m => <div key={m.id} className="document-row">
                    <strong>{m.title}</strong><p>{m.report_title} · page {m.page}: {m.reason}</p><label
                    className="check-row"><input type="checkbox" disabled={busy} checked={m.approved}
                                                 onChange={e => change({
                                                     evidence_proposal_id: m.id,
                                                     checked: e.target.checked
                                                 })}/>I checked the original — link this evidence</label></div>)}
                </section>}{p.document_proposals.length > 0 &&
            <section className="panel"><h2>Actions found in your documents</h2><p className="quiet">AI-extracted
                candidates. Compare each with the original PDF before adding it to your route. Dates are quoted, not
                calculated deadlines.</p>{p.document_proposals.map(d => <div className="document-row" key={d.id}>
                <strong>{d.instruction}</strong><p>{d.title} · page {d.page}: {d.evidence}</p>{d.date_as_written &&
                <p>Date as written: {d.date_as_written}</p>}<label className="check-row"><input type="checkbox"
                                                                                                disabled={busy}
                                                                                                checked={profile.approved_document_actions.includes(d.id)}
                                                                                                onChange={e => change({
                                                                                                    proposal_id: d.id,
                                                                                                    checked: e.target.checked
                                                                                                })}/>Verified against
                original — add to my route</label></div>)}</section>}<FormFiller city={p.city}
                                                                                 workspace={w}/><DocumentPanel
            documents={w.case.documents} disabled={busy} loading={busy} error={error}
            onAnalyze={async (file, consent) => {
                if (lock.current) return false;
                lock.current = true;
                setBusy(true);
                setError('');
                try {
                    await analyzeDocument(w.case.id, file, consent);
                    setW(await readWorkspace(w.case.id));
                    return true
                } catch (e) {
                    setError(e instanceof Error ? e.message : 'Document review failed');
                    return false
                } finally {
                    lock.current = false;
                    setBusy(false)
                }
            }}/></div>}
        {(tab === 'places' || tab === 'help') && <div className="stack">
            <section className="panel"><h2>{tab === 'places' ? 'Relevant places' : 'Get the right human help'}</h2><p
                className="quiet">{tab === 'places' ? 'Find practical services for your route. Confirm office jurisdiction and service eligibility before travelling.' : 'Choose the difficulty you are facing. Pratica will show appropriate free or professional assistance.'}</p>{tab === 'help' &&
                <div
                    className="choice-row">{[['', 'No extra help'], ['paperwork', 'Paperwork'], ['legal', 'Legal issue / refusal'], ['language', 'Language barrier']].map(([value, label]) =>
                    <button key={value} className={`answer-button ${a.problem === value ? 'chosen' : ''}`}
                            disabled={busy} onClick={() => answer('problem', value)}>{label}</button>)}</div>}
                <form className="city-form" onSubmit={e => {
                    e.preventDefault();
                    setGps(null);
                    void answer('city', city.trim())
                }}><input aria-label="Municipality for services" placeholder="Enter municipality" value={city}
                          maxLength={80} onChange={e => setCity(e.target.value)}/>
                    <button className="btn primary" disabled={busy}>Find services</button>
                </form>
                {p.city && <div className="button-row">
                    <button className="btn secondary" onClick={() => {
                        if (!navigator.geolocation) {
                            setGeoError('Location unavailable. Use map links.');
                            return
                        }
                        if (!window.confirm('Share approximate location with the map provider for nearby search?')) return;
                        setGeoError('');
                        navigator.geolocation.getCurrentPosition(pos => setGps({
                            lat: Math.round(pos.coords.latitude * 1000) / 1000,
                            lon: Math.round(pos.coords.longitude * 1000) / 1000
                        }), () => setGeoError('Location permission denied or unavailable. Use city results.'), {
                            timeout: 8000,
                            enableHighAccuracy: false
                        })
                    }}><Navigation size={17}/>Use my location
                    </button>
                    {gps &&
                        <button className="btn secondary" onClick={() => setGps(null)}>Use city centre instead</button>}
                </div>}{geoError && <p className="error-text">{geoError}</p>}</section>
            {tab === 'places' && p.city && <JourneyPanel key={w.case.id + ':' + w.case.updated_at} w={w}/>}{!p.city ?
            <p>Choose the municipality to see relevant places and directions.</p> :
            <div className="services-grid">{(tab === 'places' ? placeList : helpList).map(s => <PlaceCard w={w}
                                                                                                          key={s.id + ':' + p.city}
                                                                                                          service={s}
                                                                                                          city={p.city}
                                                                                                          location={gps}/>)}</div>}{tab === 'places' && p.city && !placeList.length &&
            <p>No in-person visit is currently suggested. Follow the online route first.</p>}{tab === 'help' && <>
            <MessagePanel w={w}/><ConsultationPanel w={w}/></>}</div>}
        <RouteGlossary w={w}/>
        <div className="button-row">
            <button className="btn secondary" onClick={() => download('pratica-preparation.txt', brief(w))}><Download
                size={17}/>Save preparation sheet
            </button>
        </div>
        <details className="source-note">
            <summary>Sources & limitations</summary>
            <p>{p.source_status}</p>{w.case.sources.map(s => <a className="line" key={s.id} href={s.url} target="_blank"
                                                                rel="noopener noreferrer">{s.title} ↗</a>)}</details>
    </main>
}
