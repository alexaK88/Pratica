import {useEffect,useRef,useState} from 'react';
import {MapPin,Route,Navigation,CheckCircle2,ArrowRight,CalendarDays,ExternalLink} from 'lucide-react';
import type {JourneyStop,Place,Workspace} from '../../types/navigator';
import {cityPlaces,call} from '../../services/navigator';
import {optimizeStops,routeUrl,hasCoordinates,type Coordinates,type ChosenStop} from './journeyMath';

const liveKinds=new Set(['post','questura','registry','lawyer','community']);
function Visit({stop,city,chosen,onChoose}:{stop:JourneyStop;city:string;chosen:Place|undefined;onChoose:(p:Place|undefined)=>void}){
 const [open,setOpen]=useState(false),[candidates,setCandidates]=useState<Place[]>([]),[loading,setLoading]=useState(false),[message,setMessage]=useState(''),[address,setAddress]=useState('');
 const controller=useRef<AbortController|null>(null);
 useEffect(()=>()=>controller.current?.abort(),[]);
 async function search(){controller.current?.abort();const c=new AbortController();controller.current=c;setLoading(true);setMessage('');try{const r=await cityPlaces(city,stop.category,c.signal);if(!c.signal.aborted){setCandidates(r.places);setMessage(r.message)}}catch{if(!c.signal.aborted)setMessage('Search unavailable. Use the directory or map search.')}finally{if(!c.signal.aborted)setLoading(false)}}
 const all=[...stop.service.local_listings,...candidates].filter((x,i,a)=>a.findIndex(y=>y.address===x.address&&y.name===x.name)===i);
 return <div className="journey-visit"><div className="journey-visit-title"><span className="journey-marker"><MapPin size={17}/></span><div><strong>{stop.title}</strong><p className="quiet">{stop.detail}</p></div></div>
 {chosen?<div className="journey-selected"><CheckCircle2 size={17}/><div><strong>{chosen.name}</strong><small>{chosen.address}</small></div><button className="text-button" onClick={()=>{onChoose(undefined);setOpen(true)}}>Change</button></div>:<button className="btn secondary" onClick={()=>setOpen(!open)}>{open?'Hide options':'Choose a place'}<ArrowRight size={16}/></button>}
 {open&&!chosen&&<div className="journey-options"><p className="quiet">Only add a visit after checking that you need it, the office provides the service and you can access it.</p>{all.map((p,i)=><div className="journey-candidate" key={i}><strong>{p.name}</strong><small>{p.address}</small>{p.note&&<small>{p.note}</small>}{p.source_url&&<a href={p.source_url} target="_blank" rel="noreferrer">Source ↗</a>}<button className="btn secondary" onClick={()=>{onChoose(p);setOpen(false)}}>Add confirmed visit</button></div>)}
 <div className="button-row">{liveKinds.has(stop.category)&&<button className="btn secondary" disabled={loading} onClick={search}>{loading?'Searching…':'Find more places'}</button>}<a className="btn secondary" href={stop.service.search_url} target="_blank" rel="noreferrer">Map search <ExternalLink size={14}/></a>{stop.service.official_url&&<a className="btn secondary" href={stop.service.official_url} target="_blank" rel="noreferrer">Official directory ↗</a>}</div>{message&&<small className="quiet" role="status">{message}</small>}
 <form className="city-form" onSubmit={e=>{e.preventDefault();const clean=address.trim();if(!clean)return;const destination=`${clean}, ${city}, Italia`;onChoose({name:'My confirmed location',address:destination,directions_url:'https://www.google.com/maps/dir/?'+new URLSearchParams({api:'1',destination})});setOpen(false)}}><input aria-label={`Confirmed address for ${stop.title}`} placeholder="Or enter confirmed office address" value={address} maxLength={200} onChange={e=>setAddress(e.target.value)}/><button className="btn primary" disabled={!address.trim()}>Add</button></form></div>}
 </div>
}
export default function JourneyPanel({w}:{w:Workspace}){
 const [selected,setSelected]=useState<Record<string,Place>>({}),[origin,setOrigin]=useState<Coordinates|null>(null),[geoError,setGeoError]=useState(''),[optimizing,setOptimizing]=useState(false),[mode,setMode]=useState<'walking'|'driving'|'transit'>('walking');
 // The component is keyed by workspace version in its parent. Changed requirements
 // invalidate all provisional destinations instead of silently recycling a wrong office.
 const journey=w.journey;
 if(!journey||!w.plan.city)return null;
 const ready=journey.stops.filter(s=>!s.blockers.length&&s.stage==='errands');
 const future=journey.stops.filter(s=>s.blockers.length||s.stage==='appointment');
 const picked=ready.filter(s=>selected[s.id]).map(s=>({stop:s,place:selected[s.id]}));
 const route=optimizeStops(picked,origin);
 const link=routeUrl(route.stops,mode);
 function choose(id:string,p:Place|undefined){setSelected(old=>{const next={...old};if(p)next[id]=p;else delete next[id];return next})}
 async function locate(){
  if(!navigator.geolocation){setGeoError('Location not available. You can still open directions.');return}
  const missing=picked.filter(x=>!hasCoordinates(x.place));
  if(missing.length&&!window.confirm('Send only the selected public office or business addresses to Geoapify to estimate coordinates? Your own location stays in this browser. Do not enter your home address.'))return;
  setGeoError('');setOptimizing(true);
  try{
   const location=await new Promise<GeolocationPosition>((resolve,reject)=>navigator.geolocation.getCurrentPosition(resolve,reject,{timeout:8000,enableHighAccuracy:false}));
   setOrigin({lat:Math.round(location.coords.latitude*1000)/1000,lon:Math.round(location.coords.longitude*1000)/1000});
   if(missing.length){const r=await call<{locations:Record<string,Coordinates>;message:string}>('/navigator/journey/geocode','POST',{addresses:missing.map(x=>x.place.address),consent:true});
    setSelected(old=>{const next={...old};for(const item of missing){const id=item.stop.id,coord=r.locations[item.place.address];if(coord&&next[id]?.address===item.place.address)next[id]={...next[id],...coord}}return next});setGeoError(r.message);
   }
  }catch{setGeoError('Location or geocoding unavailable. You can still use preparation-order directions.')}finally{setOptimizing(false)}
 }
 function numbered(stops:ChosenStop[]){return stops.map(({stop,place},i)=><div className="journey-leg" key={stop.id}><span>{i+1}</span><div><strong>{place.name}</strong><small>{stop.title} · {place.address}</small></div><a href={routeUrl([{stop,place}],mode)} target="_blank" rel="noreferrer" aria-label={`Directions to ${place.name}`}><Navigation size={18}/></a></div>)}
 return <section className="panel journey-panel" aria-labelledby="journey-title"><div className="autopilot-heading"><span className="autopilot-icon"><Route size={24}/></span><div><div className="eyebrow">FEWER UNNECESSARY TRIPS</div><h2 id="journey-title">Plan your errands</h2></div></div><p className="quiet">Pratica separates online checks, errands you can plan now and visits that depend on later steps.</p>
 {journey.online_first.length>0&&<div className="journey-online"><strong>Check online first</strong>{journey.online_first.map((x,i)=><div key={i}>{x.action?<a href={x.action.url} target="_blank" rel="noreferrer">{x.title} ↗</a>:x.title}</div>)}</div>}
 {ready.length?<><h3>Choose only the visits you need</h3>{ready.map(stop=><Visit key={stop.id} stop={stop} city={w.plan.city} chosen={selected[stop.id]} onChoose={p=>choose(stop.id,p)}/>)}</>:<p className="quiet">No physical errand is currently ready to plan. Continue with the online checks or document preparation.</p>}
 {picked.length>0&&<div className="journey-output"><h3>Your trip · {picked.length} {picked.length===1?'stop':'stops'}</h3>{numbered(route.stops)}<label className="line">Travel mode<select value={mode} onChange={e=>setMode(e.target.value as typeof mode)}><option value="walking">Walking</option><option value="driving">Driving</option><option value="transit">Public transport</option></select></label>{picked.length>1&&<button className="btn secondary" disabled={optimizing} onClick={locate}><Navigation size={17}/>{optimizing?'Optimizing…':origin?'Update starting location':'Optimize from my location'}</button>}{geoError&&<p className="quiet">{geoError}</p>}{route.distanceKm!==null?<p className="quiet">{route.distanceKm.toFixed(1)} km approximate straight-line path from your location. Not road distance or travel time.</p>:<p className="quiet">Stops follow preparation order. Geographic optimization needs coordinates for every stop and a starting location.</p>}<a className="btn primary" href={link} target="_blank" rel="noreferrer">Open directions <ExternalLink size={16}/></a>{mode==='transit'&&picked.length>1&&<small>Public transport may not support intermediate stops. Use the individual directions if needed.</small>}<small>Confirm opening hours, appointment access and requirements before leaving. Map apps may use your location when opened.</small></div>}
 {future.length>0&&<details className="journey-future"><summary><CalendarDays size={18}/> Later visits · {future.length}</summary>{future.map(s=><div key={s.id} className="document-row"><strong>{s.title}</strong><p>{s.detail}</p>{s.blockers.length>0&&<small>First address: {s.blockers.join(' · ')}</small>}{s.stage==='appointment'&&<small>Separate appointment stage; use the actual notice.</small>}<p><a href={s.service.official_url||s.service.search_url} target="_blank" rel="noreferrer">Verify location / instructions ↗</a></p></div>)}</details>}
 </section>
}
