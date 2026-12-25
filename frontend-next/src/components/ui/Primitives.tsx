import { useEffect, useId, useRef, type InputHTMLAttributes, type ReactNode } from 'react';
import { Button } from '../Button';
export function Card({children,title}: {children:ReactNode;title?:string}) {return <section className="panel">{title&&<h2>{title}</h2>}{children}</section>;}
export function Field({label,error,id,...props}: InputHTMLAttributes<HTMLInputElement>&{label:string;error?:string}) {
  const generated=useId(); const fieldId=id??generated; return <div className="field"><label htmlFor={fieldId}>{label}</label><input {...props} id={fieldId} aria-invalid={!!error} aria-describedby={error?`${fieldId}-error`:undefined}/>{error&&<span className="field-error" id={`${fieldId}-error`}>{error}</span>}</div>;
}
export function Status({children,tone='neutral'}:{children:ReactNode;tone?:'neutral'|'success'|'warning'|'danger'}) {return <span className={`status status-${tone}`}><span className="status-dot" aria-hidden="true"/>{children}</span>;}
export function EmptyState({title,children}:{title:string;children:ReactNode}) {return <div className="empty-state"><h2>{title}</h2><p>{children}</p></div>;}
export function Dialog({open,onClose,title,children}:{open:boolean;onClose:()=>void;title:string;children:ReactNode}) {
  const ref=useRef<HTMLDialogElement>(null); const titleId=useId();
  useEffect(()=>{const el=ref.current; if(!el)return; if(open&&!el.open)el.showModal(); if(!open&&el.open)el.close();},[open]);
  return <dialog ref={ref} aria-labelledby={titleId} className="ui-dialog" onCancel={event=>{event.preventDefault();onClose();}}><h2 id={titleId}>{title}</h2>{children}<div className="dialog-actions"><Button onClick={onClose}>Close</Button></div></dialog>;
}
