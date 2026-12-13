import {useLearning} from './LearningPreferences';
// Only exact, non-ambiguous field labels. Explain rather than guess a person's role.
const meanings:Record<string,string>={
 'nome':'Given name. Check whose information this section requests.',
 'cognome':'Family name or surname. Check whose information this section requests.',
 'nome del richiedente':'Applicant’s given name.',
 'cognome del richiedente':'Applicant’s family name.',
 'nome richiedente':'Applicant’s given name.',
 'cognome richiedente':'Applicant’s family name.',
 'comune':'Municipality. The form’s section determines whether it means the place of birth, residence or competent office.',
 'residenza':'Registered residence. Do not automatically substitute a temporary accommodation address.',
 'domicilio':'Domicile or contact location in the relevant context; not necessarily the registered residence.',
 'firma':'Signature. Check which person is required to sign; Pratica does not sign forms.',
 'data di nascita':'Date of birth. Follow the form’s date format.',
 'luogo di nascita':'Place of birth, not current municipality.',
 'codice fiscale':'Italian tax identification code. Copy the official value rather than guessing it.',
};
export default function FieldHelp({label}:{label:string}){const {depth}=useLearning();const meaning=meanings[label.trim().toLowerCase().replace(/\s+/g,' ')];return meaning&&depth!=='quick'?<small className="learning-field">{meaning}</small>:null}
