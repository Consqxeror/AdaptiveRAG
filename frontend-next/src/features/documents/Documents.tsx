import { useQuery } from '@tanstack/react-query';
import { readApi } from '../../lib/api/client';
import { parseDocuments } from '../../types/domain';
import { Card, EmptyState, Status } from '../../components/ui/Primitives';
import { LEGACY_URL } from '../../components/layout/Layout';
export function Documents({ownerId}:{ownerId:string}) {
  const query=useQuery({queryKey:['private',ownerId,'documents'],gcTime:0,staleTime:0,queryFn:async({signal})=>parseDocuments(await readApi('/documents',signal))});
  if(query.isPending)return <p role="status">Loading documents…</p>;
  if(query.isError)return <p role="alert">Documents unavailable. Check your session in the existing website.</p>;
  return <Card title="Document library"><p className="fine">Read-only preview · upload and manage files in the existing website.</p>{query.data.length? <ul className="record-list">{query.data.map(doc=><li key={doc.id}><div><strong>{doc.name}</strong><p>{doc.kind.toUpperCase()} · {doc.chunks} chunks</p></div><Status tone={doc.status==='ready'?'success':doc.status==='failed'?'danger':'neutral'}>{doc.status}</Status></li>)}</ul>:<EmptyState title="No documents">Upload a document to your private library to begin.</EmptyState>}<a className="button" href={LEGACY_URL}>Manage documents</a></Card>;
}
