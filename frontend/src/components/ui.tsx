import type { ReactNode, ButtonHTMLAttributes } from 'react';
import { ArrowRight, Sparkles, AlertCircle, LoaderCircle, ArrowUpRight, Check, MessageSquare, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
export function Logo({ small = false }: { small?: boolean }) { return <Link to="/" className="brand" aria-label="InterviewMate home"><span className="brand-mark"><MessageSquare size={small ? 19 : 23}/><Check size={11} className="brand-check"/></span><span>InterviewMate<span className="brand-ai">AI</span></span></Link>; }
export function Button({ children, busy, variant = 'primary', className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { busy?: boolean; variant?: string }) { return <button className={`btn btn-${variant} ${className}`} disabled={busy || props.disabled} {...props}>{busy && <LoaderCircle size={17} className="spin"/>}{children}</button>; }
export function PageHeading({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description?: string; action?: ReactNode }) { return <div className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{action}</div>; }
export function EmptyState({ icon, title, description, action }: { icon?: ReactNode; title: string; description: string; action?: ReactNode }) { return <div className="empty-state"><div className="empty-icon">{icon || <Sparkles size={25}/>}</div><h3>{title}</h3><p>{description}</p>{action}</div>; }
export function ErrorBox({ error, retry }: { error?: string | null; retry?: () => void }) { if (!error) return null; return <div className="error-box" role="alert"><AlertCircle size={19}/><span>{error}</span>{retry && <button onClick={retry}>Try again</button>}</div>; }
export function Loading() { return <div className="loading-state" role="status"><LoaderCircle className="spin" size={26}/><span>Getting things ready…</span></div>; }
export function Page({ children }: { children: ReactNode }) { return <motion.div initial={false} className="page">{children}</motion.div>; }
export function Pill({ children, tone = 'green' }: { children: ReactNode; tone?: string }) { return <span className={`pill pill-${tone}`}>{children}</span>; }
export function TextLink({ to, children }: { to: string; children: ReactNode }) { return <Link className="text-link" to={to}>{children}<ArrowRight size={15}/></Link>; }
export function SectionTitle({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) { return <div className="section-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>; }
export function Toggle({ checked, onChange, label, description }: { checked: boolean; onChange: (value: boolean) => void; label: string; description?: string }) {
  return <label className="toggle-row">
    <span className="toggle-copy"><strong>{label}</strong>{description && <small>{description}</small>}</span>
    <input className="toggle-input" type="checkbox" role="switch" checked={checked} aria-label={label} onChange={event => onChange(event.target.checked)}/>
    <span className="toggle-control" aria-hidden="true"><span/></span>
  </label>;
}
export function Modal({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) { return <div className="modal-backdrop" onClick={onClose}><section className="modal" role="dialog" aria-modal="true" aria-label={title} onClick={e => e.stopPropagation()}><div className="section-heading"><h2>{title}</h2><button className="icon-btn" onClick={onClose} aria-label="Close dialog"><X size={20}/></button></div>{children}</section></div>; }
export function MetricBar({ label, value }: { label: string; value: number }) { return <div className="metric-bar"><div><span>{label.replace(/_/g, ' ')}</span><strong>{Math.round(value || 0)}<small>/100</small></strong></div><div className="bar-track"><motion.div initial={{ width: 0 }} animate={{ width: `${Math.min(100, value || 0)}%` }} transition={{ duration: 0.7 }}/></div></div>; }
export const formatDate = (value?: string) => value ? new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : 'Today';
export const formatTime = (seconds: number) => `${Math.floor(Math.max(0, seconds) / 60).toString().padStart(2, '0')}:${Math.floor(Math.max(0, seconds) % 60).toString().padStart(2, '0')}`;
