import type {Learning} from './education';
import type { AdministrativeCase } from './case';
export type Goal = 'residence_permit_renewal' | 'hospitality' | 'residence_change';
export type Answers = {city:string;permit:string;housing:string;guest:string;registration:string;problem:string;copies:string};
export interface Profile {goal:Goal;answers:Answers;reviewed_steps:string[];available_documents:string[];approved_document_actions:string[];related_case_ids:string[];parent_case_id:string|null;evidence_bindings:Record<string,string>}
export interface Step {id:string;title:string;detail:string;actor:string;service:string|null;action:{label:string;url:string}|null}
export interface Evidence {id:string;title:string;detail:string;source:string|null}
export interface Question {id:keyof Answers;title:string;options:{label:string;value:string}[]}
export interface Place {name:string;address:string;directions_url:string;source_url?:string;note?:string;distance_km?:number;lat?:number;lon?:number}
export interface Service {id:string;title:string;note:string;search_url:string;official_url:string|null;local_listings:Place[];nearby_url:string}
export interface DocumentProposal {id:string;instruction:string;page:number;evidence:string;date_as_written:string;title:string;reminder_date:string|null}
export interface Plan {document_proposals:DocumentProposal[];evidence_proposals:EvidenceProposal[];goal:Goal;title:string;summary:string;steps:Step[];documents:Evidence[];questions:Question[];warnings:string[];services:Service[];service_categories:string[];city:string;source_status:string}
export interface Workspace {case:AdministrativeCase & {navigator_profile:Profile};plan:Plan;next_step_id:string|null;compiler:PreparationGraph;related_cases:RelatedCase[];parent_case:{id:string;title:string}|null;journey:Journey;learning?:Learning}
export interface Places {status:string;places:Place[];message:string}
export interface Consultation {id:string;case_id:string;provider_id:string;status:string;question:string;review:string;snapshot: {procedure?:string;municipality?:string;status?:string;tasks?:{title:string;status:string}[];notes?:string[]};claimed:boolean}
export interface Preview {id:string;procedure:string;municipality:string;status:string;preview_version:string;tasks:{title:string;status:string}[];notes:string[]}
export const emptyAnswers:Answers={city:'',permit:'',housing:'',guest:'',registration:'',problem:'',copies:''};
export const goals:{id:Goal;title:string;detail:string;symbol:string}[]=[{id:'residence_permit_renewal',title:'Renew my residence permit',detail:'Application kit, evidence and submission',symbol:'permit'},{id:'hospitality',title:'Declare hospitality',detail:'Host declaration and local authority',symbol:'home'},{id:'residence_change',title:'Register or change my address',detail:'Anagrafe, documents and online services',symbol:'map'}];

export interface PreparationNode {id:string;title:string;kind:'step'|'evidence'|'question';reported:boolean;dependencies:string[];status:'ready'|'blocked'|'addressed';blockers:string[];unlocks:number;detail:string;reference_id:string;service:string|null;action:Step['action'];actor?:string}
export interface PreparationGraph {version:string;nodes:PreparationNode[];ready_ids:string[];blocked_ids:string[];addressed_ids:string[];submission_ids:string[];notice:string}
export interface RouteComparison {added:string[];removed:string[];changed:string[];review_reset:string[];services_added:string[];services_removed:string[];ready_before:number;ready_after:number;blocked_before:number;blocked_after:number}
export interface Simulation {comparison:RouteComparison;compiler:PreparationGraph;warnings:string[];answers:Answers}

export interface RelatedCase {id:string;title:string;city:string;reviewed:number;total:number;same_city:boolean}

export interface EvidenceProposal {id:string;document_id:string;title:string;report_title:string;page:number;reason:string;approved:boolean}

export interface JourneyStop {id:string;category:string;title:string;detail:string;stage:'errands'|'appointment';after:string[];blockers:string[];service:Service}
export interface Journey {stops:JourneyStop[];online_first:{title:string;action:Step['action']}[];notice:string}
