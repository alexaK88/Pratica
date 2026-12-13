export type LearningDepth = 'quick' | 'guided' | 'learn';
export type LearningLanguage = 'it' | 'es' | 'fr' | 'uk' | 'ru' | 'ar' | 'de';
export interface LearningSource {label:string;url:string}
export interface LearningTerm {term:string;meaning:string;source:LearningSource|null}
export interface LearningNote {why:string;avoid:string;terms:string[];sources:LearningSource[];factors:string[];unlocks:string[];waiting:string[]}
export interface Learning {version:string;source_status:string;nodes:Record<string,LearningNote>;services:Record<string,LearningNote>;glossary:Record<string,LearningTerm>}
export interface LearningTranslation {language:LearningLanguage;translation:{why:string;avoid:string};notice:string}
