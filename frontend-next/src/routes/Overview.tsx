import { useQuery } from '@tanstack/react-query';
import { Activity, ArrowUpRight, Database, RefreshCw, Server, Layers3 } from 'lucide-react';
import { motion } from 'motion/react';
import { Button } from '../components/Button';
import { getReadiness } from '../lib/health';
export function Overview() {
  const status = useQuery({queryKey: ['backend', 'readiness'], queryFn: ({signal}) => getReadiness(signal)});
  const data = status.data;
  const available = status.isSuccess && !status.isError;
  return <motion.section initial={{opacity: 0}} animate={{opacity: 1}} transition={{duration: .18}}>
    <p className="eyebrow"><span className="dot"/> PHASE 02 · WEBSITE FOUNDATION</p>
    <h1>Intelligence grounded<br className="hidden sm:block"/> in evidence<span className="accent">.</span></h1>
    <p className="intro">A modern React foundation for AdaptiveRAG. Your existing document intelligence workspace remains available while we migrate the interface incrementally.</p>
    <a className="primary button" href="http://127.0.0.1:8000/">Open working website <ArrowUpRight size={17}/></a>
    <section className="runtime" aria-labelledby="runtime-heading">
      <div className="section-head"><div><p className="eyebrow">LIVE CONNECTION</p><h2 id="runtime-heading">Runtime readiness</h2></div><Button disabled={status.isFetching} onClick={() => void status.refetch()}><RefreshCw size={16} aria-hidden="true"/> {status.isFetching ? 'Checking…' : 'Refresh'}</Button></div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3" aria-live="polite">
        <article className="panel"><Server size={21}/><p>Backend</p><strong>{status.isPending ? 'Checking' : available ? 'Connected' : 'Unavailable'}</strong></article>
        <article className="panel"><Database size={21}/><p>Database</p><strong>{available ? data?.database_engine === 'sqlite' ? 'SQLite' : 'PostgreSQL' : 'Not confirmed'}</strong></article>
        <article className="panel"><Activity size={21}/><p>Configured mode</p><strong>{available ? data?.mode === 'ai' ? 'Local AI' : 'Evidence search' : 'Unknown'}</strong></article>
      </div>
      {status.isError && <p role="alert" className="notice">Backend readiness could not be confirmed. Start the Python server on port 8000 and retry.</p>}
      <p className="fine">This checks database connectivity and configured mode only. It does not verify AI model readiness, inference quality, or production security.</p>
    </section>
    <div className="migration"><Layers3 size={22}/><div><strong>Incremental migration</strong><p>Login, uploads, chat and research workflows still run in the original website. The React preview does not simulate these services.</p></div></div>
  </motion.section>;
}
