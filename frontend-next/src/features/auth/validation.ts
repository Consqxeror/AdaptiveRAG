export type AuthFields={name:string;email:string;password:string};
export function validateAuth(fields:AuthFields, register:boolean):string|null {
  if(register && (!fields.name.trim() || fields.name.length>100))return 'Enter your name (up to 100 characters).';
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(fields.email.trim()))return 'Enter a valid email address.';
  if(!fields.password.length || fields.password.length>128 || (register&&fields.password.length<10))return register?'Use a password with 10–128 characters.':'Enter your password (up to 128 characters).';
  return null;
}
