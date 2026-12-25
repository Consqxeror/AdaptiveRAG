export type Row = Record<string, unknown>;
export function record(v:unknown):Row { if(!v || typeof v!=='object'||Array.isArray(v))throw new Error('Invalid server record');return v as Row; }
export function text(v:unknown):string {return typeof v==='string'?v:'';}
export function rows(v:unknown):Row[] {if(!Array.isArray(v))throw new Error('Invalid server list');return v.map(record);}
export function id(v:unknown):string {if(typeof v!=='string'||! /^[a-zA-Z0-9-]{1,100}$/.test(v))throw new Error('Invalid resource identifier');return v;}
export function num(v:unknown):number|null {return typeof v==='number'&&Number.isFinite(v)?v:null;}
export function list(v:unknown):Row[]{return v==null?[]:rows(v);}
export function ready(docs:Row[]):Row[]{return docs.filter(d=>d.status==='ready');}
export function validateQuestion(q:string,selected:string[],compare=false):string {if(q.trim().length<2||q.length>3000)return 'Enter a question between 2 and 3000 characters.';if(new Set(selected).size!==selected.length||selected.length<(compare?2:1)||selected.length>(compare?5:50))return compare?'Select 2–5 ready documents.':'Select 1–50 ready documents.';return '';}
export function terminal(v:unknown){return ['succeeded','failed','cancelled'].includes(text(v));}
export function percent(v:unknown){const n=num(v);return n===null?'N/A':`${(100*n).toFixed(1)}%`;}
export function date(v:unknown){const n=num(v);return n===null?'—':new Date(n*1000).toLocaleDateString();}
export function validateFile(name:string,size:number){return !/\.(pdf|docx|txt)$/i.test(name)?'Choose PDF, DOCX or TXT.':size<=0||size>25*1024*1024?'File must be nonempty and at most 25 MiB.':'';}
export function evaluationQuestions(raw:string,selected:string[]):Row[]{const parsed=rows(JSON.parse(raw));if(!parsed.length||parsed.length>500)throw new Error('Provide 1–500 labeled questions.');return parsed.map(r=>{const question=text(r.question).trim();const refs=r.relevant_document_ids??[];if(question.length<2||question.length>1000||!Array.isArray(refs)||refs.some(x=>typeof x!=='string'||!selected.includes(x))||!(r.answerable===undefined||r.answerable===null||typeof r.answerable==='boolean'))throw new Error('Check questions, answerability labels and selected reference IDs.');return {question,relevant_document_ids:refs,answerable:r.answerable??null};});}
