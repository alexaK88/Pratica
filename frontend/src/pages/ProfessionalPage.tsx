import {useState, useEffect} from 'react';
import {Users, RefreshCw} from 'lucide-react';
import type {Consultation} from '../types/navigator';
import {listConsultations, claimConsultation, actConsultation} from '../services/navigator';

export default function ProfessionalPage() {
    const [token, setToken] = useState('');
    const [items, setItems] = useState<Consultation[]>([]);
    const [drafts, setDrafts] = useState<Record<string, string>>({});
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);

    async function reload() {
        setItems(await listConsultations('professional'))
    }

    useEffect(() => {
        void reload().catch(e => setError(e.message))
    }, []);

    async function run(fn: () => Promise<void>) {
        setBusy(true);
        setError('');
        try {
            await fn();
            await reload()
        } catch (e) {
            setError(e instanceof Error ? e.message : 'Request failed')
        } finally {
            setBusy(false)
        }
    }

    return <main className="nav-main">
        <div className="eyebrow">PRATICA CONNECT</div>
        <h1>Reviewer workspace</h1><p className="quiet">Demonstration only — no licensed provider account. Open an
        invitation in a separate browser session to review the selected case snapshot.</p>
        <section className="panel"><h2><Users size={20}/> Redeem consultation</h2>
            <form className="city-form" onSubmit={e => {
                e.preventDefault();
                void run(async () => {
                    await claimConsultation(token.trim());
                    setToken('')
                })
            }}><input aria-label="One-time invitation token" placeholder="Paste invitation token" autoComplete="off"
                      value={token} onChange={e => setToken(e.target.value)}/>
                <button className="btn primary" disabled={busy || token.trim().length < 40}>Open request</button>
            </form>
        </section>
        <div className="section-heading"><h2>Shared cases</h2>
            <button className="btn secondary" disabled={busy} onClick={() => run(async () => {
            })}><RefreshCw size={17}/>Refresh
            </button>
        </div>
        {!items.length && <p className="quiet">No consultations assigned to this session.</p>}{items.map(c => <article
        className="panel" key={c.id}>
        <div className="section-heading">
            <h3>{c.snapshot.procedure?.replaceAll('_', ' ')} · {c.snapshot.municipality}</h3><span
            className="quiet">{c.status}</span></div>
        <p>{c.question}</p>{c.snapshot.tasks?.map(t => <p key={t.title} className="document-row">{t.title}
        <small> · {t.status}</small></p>)}{c.snapshot.notes?.map(n => <p key={n}>{n}</p>)}{c.status === 'pending' &&
        <div className="button-row">
            <button className="btn primary" disabled={busy} onClick={() => run(async () => {
                await actConsultation(c.id, 'accept')
            })}>Accept review
            </button>
            <button className="btn secondary" disabled={busy} onClick={() => run(async () => {
                await actConsultation(c.id, 'decline')
            })}>Decline
            </button>
        </div>}{c.status === 'accepted' && <><label className="line">Your review<textarea rows={4} maxLength={2000}
                                                                                          value={drafts[c.id] || ''}
                                                                                          onChange={e => setDrafts(old => ({
                                                                                              ...old,
                                                                                              [c.id]: e.target.value
                                                                                          }))}/></label>
        <button className="btn primary" disabled={busy || (drafts[c.id] || '').trim().length < 10}
                onClick={() => run(async () => {
                    await actConsultation(c.id, 'review', drafts[c.id])
                })}>Publish review
        </button>
    </>}{c.review && <div className="inset">{c.review}</div>}</article>)}{error &&
        <p role="alert" className="error-text">{error}</p>}</main>
}
