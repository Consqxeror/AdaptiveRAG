import type { ReactNode } from 'react';
import { useSession } from '../auth/session';
import { EmptyState } from '../../components/ui/Primitives';
import { Link } from 'react-router-dom';
import type { Profile } from '../../types/domain';
export function PrivateBoundary({children}:{children:(profile:Profile)=>ReactNode}) {
  const session=useSession();
  if(session.isPending)return <p role="status">Checking session…</p>;
  if(session.isError)return <EmptyState title="Session check unavailable">The backend could not be reached. Start the local server and retry.</EmptyState>;
  if(!session.data)return <><EmptyState title="Sign in required">Sign in before viewing private records.</EmptyState><Link className="button primary" to="/login">Sign in</Link></>;
  return <div key={session.data.id}>{children(session.data)}</div>;
}
