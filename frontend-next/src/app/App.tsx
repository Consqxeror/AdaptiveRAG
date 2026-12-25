import { HashRouter, Route, Routes } from 'react-router-dom';
import { Providers } from './Providers';
import { ErrorBoundary } from './ErrorBoundary';
import { Layout } from '../components/layout/Layout';
import { Overview } from '../routes/Overview';
import { Stack } from '../routes/Stack';
import { Design } from '../routes/Design';
import { PrivateBoundary } from '../features/workspace/PrivateBoundary';
import { Library, DocumentDetail } from '../features/documents/Library';
import { Chat } from '../features/chat/Chat';
import { Comparison } from '../features/comparison/Comparison';
import { Evidence } from '../features/evidence/Evidence';
import { Evaluation } from '../features/evaluation/Evaluation';
import { Settings } from '../features/settings/Settings';
import { Landing } from '../features/landing/Landing';
import { AuthPage } from '../features/auth/AuthPage';
import { History } from '../features/history/History';
export function App(){return <ErrorBoundary><Providers><HashRouter><Routes><Route index element={<Landing/>}/><Route path="login" element={<AuthPage key="login" register={false}/>}/><Route path="register" element={<AuthPage key="register" register/>}/><Route element={<Layout/>}><Route path="foundation" element={<Overview/>}/><Route path="stack" element={<Stack/>}/><Route path="design" element={<Design/>}/><Route path="workspace" element={<PrivateBoundary>{profile=><Chat key="new" owner={profile.id}/>}</PrivateBoundary>}/><Route path="workspace/:conversationId" element={<PrivateBoundary>{profile=><Chat owner={profile.id}/>}</PrivateBoundary>}/><Route path="documents" element={<PrivateBoundary>{profile=><Library owner={profile.id}/>}</PrivateBoundary>}/><Route path="documents/:documentId" element={<PrivateBoundary>{profile=><DocumentDetail owner={profile.id}/>}</PrivateBoundary>}/><Route path="evidence" element={<PrivateBoundary>{profile=><Evidence owner={profile.id}/>}</PrivateBoundary>}/><Route path="evidence/:messageId" element={<PrivateBoundary>{profile=><Evidence owner={profile.id}/>}</PrivateBoundary>}/><Route path="compare" element={<PrivateBoundary>{profile=><Comparison owner={profile.id}/>}</PrivateBoundary>}/><Route path="evaluation" element={<PrivateBoundary>{profile=><Evaluation owner={profile.id}/>}</PrivateBoundary>}/><Route path="settings" element={<PrivateBoundary>{profile=><Settings profile={profile}/>}</PrivateBoundary>}/><Route path="history" element={<PrivateBoundary>{profile=><History ownerId={profile.id}/>}</PrivateBoundary>}/><Route path="*" element={<section><h1>Page not found</h1><a className="button" href="#/">Return to overview</a></section>}/></Route></Routes></HashRouter></Providers></ErrorBoundary>;}
