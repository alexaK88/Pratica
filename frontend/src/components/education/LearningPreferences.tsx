import {createContext,useContext,useState} from 'react';
import type {ReactNode} from 'react';
import type {LearningDepth} from '../../types/education';
import {BookOpen} from 'lucide-react';
const KEY='pratica-learning-depth';
const Context=createContext<{depth:LearningDepth;setDepth:(depth:LearningDepth)=>void}>({depth:'guided',setDepth:()=>{}});
function savedDepth():LearningDepth {try{const v=localStorage.getItem(KEY);if(v==='quick'||v==='guided'||v==='learn')return v}catch{/* Storage may be disabled. */}return 'guided'}
export function LearningProvider({children}:{children:ReactNode}){
 const [depth,setDepth]=useState<LearningDepth>(savedDepth);
 function save(value:LearningDepth){setDepth(value);try{localStorage.setItem(KEY,value)}catch{/* No case information is stored. */}}
 return <Context.Provider value={{depth,setDepth:save}}>{children}</Context.Provider>
}
export const useLearning=()=>useContext(Context);
const modes:{id:LearningDepth;label:string;description:string}[]=[{id:'quick',label:'Quick',description:'Actions first; explanations one tap away.'},{id:'guided',label:'Guided',description:'A short reason with each action.'},{id:'learn',label:'Learn',description:'Show reasoning, vocabulary and sources.'}];
export default function LearningPreferences(){const {depth,setDepth}=useLearning();return <div className="learning-preferences"><span><BookOpen size={16}/> <strong>Guidance</strong></span><div className="learning-modes" role="group" aria-label="Explanation depth">{modes.map(m=><button type="button" key={m.id} onClick={()=>setDepth(m.id)} aria-pressed={depth===m.id} title={m.description}>{m.label}</button>)}</div><small className="learning-mode-hint">{modes.find(m=>m.id===depth)?.description}</small></div>}
