import { readApi, ApiError } from '../../lib/api/client';
import { id, record, rows } from './contracts';
export async function getRow(path:string,signal?:AbortSignal){return record(await readApi(path,signal));}
export async function getRows(path:string,signal?:AbortSignal){return rows(await readApi(path,signal));}
export async function mutate(ownerId:string,path:string,method:'POST'|'DELETE',body?:unknown,idempotencyKey?:string):Promise<ReturnType<typeof record>>{
 if(!/^\/[a-z0-9/-]+$/.test(path)||path.includes('//'))throw new Error('Invalid API path');
 const session=await getRow('/auth/me');if(session.id!==ownerId||typeof session.csrf!=='string'||!session.csrf)throw new Error('Session changed. Sign in again.');
 const headers:Record<string,string>={Accept:'application/json','X-CSRF-Token':session.csrf};
 if(idempotencyKey)headers['Idempotency-Key']=idempotencyKey;
 const form=body instanceof FormData;if(body!==undefined&&!form)headers['Content-Type']='application/json';
 const response=await fetch('/api/v1'+path,{method,headers,credentials:'same-origin',cache:'no-store',body:body===undefined?undefined:form?body:JSON.stringify(body)});
 if(!response.ok){if(response.status===401)throw new ApiError(401);const value=await response.json().catch(()=>null);throw new Error(typeof value?.detail==='string'?value.detail:`Request failed (${response.status})`);}
 return record(await response.json());
}
export const documentPath=(v:unknown)=>`/documents/${id(v)}`;
