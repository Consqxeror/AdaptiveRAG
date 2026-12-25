/** Auth operations use the existing same-origin server session. No tokens are persisted. */
export async function submitAuth(register:boolean, fields:{name:string;email:string;password:string}):Promise<unknown>{
  const result=await fetch(`/api/v1/auth/${register?'register':'login'}`,{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(register?{name:fields.name.trim(),email:fields.email.trim(),password:fields.password}:{email:fields.email.trim(),password:fields.password})});
  if(!result.ok)throw new Error(result.status===401?'Invalid email or password.':result.status===409?'Unable to register with these details.':result.status===429?'Too many requests. Try again later.':result.status===422?'Please check the information entered.':'Authentication unavailable. Check the local backend.');
  return result.json();
}
export async function signOut():Promise<void>{
  const session=await fetch('/api/v1/auth/me',{credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json'}});
  if(session.status===401)return;
  if(!session.ok)throw new Error('Session check failed.');
  const payload:unknown=await session.json();
  if(!payload||typeof payload!=='object'||!('csrf' in payload)||typeof payload.csrf!=='string'||!payload.csrf)throw new Error('Session validation failed.');
  const result=await fetch('/api/v1/auth/logout',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'X-CSRF-Token':payload.csrf,Accept:'application/json'}});
  if(!result.ok&&result.status!==401)throw new Error('Sign-out failed.');
}
