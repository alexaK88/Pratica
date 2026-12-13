import {useState, useEffect, useRef} from 'react';
import {useNavigate, Link} from 'react-router-dom';
import {ArrowRight, FileBadge, House, MapPin, FolderOpen, Check, ScanLine} from 'lucide-react';
import {emptyAnswers, goals} from '../types/navigator';
import type {Goal} from '../types/navigator';
import {startWorkspace} from '../services/navigator';
import {getCases} from '../services/api';
import DocumentIntake from '../components/navigator/DocumentIntake';
import type {AdministrativeCase} from '../types/case';

export default function HomePage() {
    const [city, setCity] = useState('');
    const [busy, setBusy] = useState<Goal | null>(null);
    const lock = useRef(false);
    const [error, setError] = useState('');
    const [recent, setRecent] = useState<AdministrativeCase[]>([]);
    const navigate = useNavigate();
    useEffect(() => {
        const c = new AbortController();
        getCases(c.signal).then(r => setRecent(r.slice(0, 2))).catch(() => {
        });
        return () => c.abort()
    }, []);

    async function start(goal: Goal) {
        if (lock.current) return;
        lock.current = true;
        setBusy(goal);
        setError('');
        try {
            const w = await startWorkspace(goal, {...emptyAnswers, city: city.trim()});
            navigate('/workspace/' + w.case.id, {state: {workspace: w}})
        } catch (e) {
            setError(e instanceof Error ? e.message : 'Unable to start.')
        } finally {
            lock.current = false;
            setBusy(null)
        }
    }

    return <main className="nav-main home-main">
        <section className="home-hero">
            <div className="eyebrow">YOUR ADMINISTRATIVE NAVIGATION SYSTEM</div>
            <h1>Less paperwork.<br/><span>More life.</span></h1><p>Choose what you need to do. Get the steps, documents,
            places and people that can help you — without writing a prompt.</p>
            <div className="home-city"><MapPin size={20}/>
                <div><label htmlFor="home-city">Your municipality <span>(optional)</span></label><input id="home-city"
                                                                                                        maxLength={80}
                                                                                                        placeholder="e.g. Pavia or Torino"
                                                                                                        value={city}
                                                                                                        onChange={e => setCity(e.target.value)}/>
                </div>
            </div>
        </section>
        <DocumentIntake city={city} disabled={!!busy}
                        onReady={w => navigate('/workspace/' + w.case.id, {state: {workspace: w}})}/>
        <section aria-labelledby="goals-heading">
            <div className="section-heading"><h2 id="goals-heading">What do you need to get done?</h2><span
                className="quiet">Italy · 3 supported routes</span></div>
            <div className="goal-grid">{goals.map((g, i) => {
                const Icon = [FileBadge, House, MapPin][i];
                return <button key={g.id} className="goal-card" disabled={!!busy} onClick={() => start(g.id)}>
                    <div className="goal-icon"><Icon size={27}/></div>
                    <strong>{g.title}</strong><span>{g.detail}</span>
                    <div className="goal-cta">{busy === g.id ? 'Preparing…' : 'Start now'}<ArrowRight size={18}/></div>
                </button>
            })}</div>
            {error && <p role="alert" className="error-text">{error}</p>}</section>
        {recent.length > 0 && <section>
            <div className="section-heading"><h2>Continue a procedure</h2><Link to="/cases">See all</Link></div>
            <div className="panel compact">{recent.map(c => <Link className="recent-row" key={c.id}
                                                                  to={c.navigator_profile ? `/workspace/${c.id}` : `/cases/${c.id}`}><FolderOpen
                size={20}/><span><strong>{goals.find(g => g.id === c.procedure)?.title || 'Administrative case'}</strong><small>{c.municipality}</small></span><ArrowRight
                size={17}/></Link>)}</div>
        </section>}
        <div className="home-benefits"><span><Check size={17}/>No mandatory typing</span><span><Check size={17}/>Official source links</span><span><ScanLine
            size={17}/>Document review inside each route</span></div>
    </main>
}
