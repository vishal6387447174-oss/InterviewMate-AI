import React, { lazy, Suspense } from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import AppLayout from './layouts/AppLayout';
import './styles.css';
const Landing = lazy(() => import('./pages/Landing'));
const Auth = lazy(() => import('./pages/Auth'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Setup = lazy(() => import('./pages/Setup'));
const Live = lazy(() => import('./pages/Live'));
const ReportPage = lazy(() => import('./pages/Report'));
const Practice = lazy(() => import('./pages/Practice'));
const ResumePage = lazy(() => import('./pages/Resume'));
const Progress = lazy(() => import('./pages/Progress'));
const HistoryPage = lazy(() => import('./pages/History'));
const SettingsPage = lazy(() => import('./pages/Settings'));
class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { error: boolean }> { state = { error: false }; static getDerivedStateFromError() { return { error: true }; } render() { return this.state.error ? <div className="empty-state"><h1>Let’s get you back on track.</h1><p>An unexpected error interrupted this page.</p><button className="btn btn-primary" onClick={() => window.location.assign('/dashboard')}>Return to dashboard</button></div> : this.props.children; } }
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><ErrorBoundary><BrowserRouter><AppProvider><Suspense fallback={<div className="loading-state" role="status">Getting things ready…</div>}><Routes><Route path="/" element={<Landing/>}/><Route path="/login" element={<Auth/>}/><Route path="/signup" element={<Auth signup/>}/><Route element={<AppLayout/>}><Route path="/dashboard" element={<Dashboard/>}/><Route path="/interview/setup" element={<Setup/>}/><Route path="/interview/live" element={<Live/>}/><Route path="/interview/report/:id" element={<ReportPage/>}/><Route path="/practice" element={<Practice/>}/><Route path="/resume" element={<ResumePage/>}/><Route path="/progress" element={<Progress/>}/><Route path="/history" element={<HistoryPage/>}/><Route path="/settings" element={<SettingsPage/>}/></Route><Route path="*" element={<Navigate to="/dashboard" replace/>}/></Routes></Suspense></AppProvider></BrowserRouter></ErrorBoundary></React.StrictMode>);
