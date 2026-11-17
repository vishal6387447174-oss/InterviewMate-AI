import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, AudioLines, CalendarDays, CheckCircle2, Clock3, Filter, PlayCircle } from 'lucide-react';
import { useResource } from '../hooks/useResource';
import { EmptyState, ErrorBox, Loading, Page, PageHeading, Pill, formatDate } from '../components/ui';

export default function HistoryPage() {
  const { data, loading, error, reload } = useResource<any[]>('/history');
  const [filter, setFilter] = useState('All');
  const modes = useMemo(() => ['All', ...Array.from(new Set((data || []).map(row => row.interview_type)))], [data]);
  const rows = (data || []).filter(row => filter === 'All' || row.interview_type === filter);
  return <Page>
    <PageHeading eyebrow="YOUR INTERVIEWS" title="Every conversation leaves a lesson." description="Return to reports, continue an unfinished session, and notice how your practice changes." action={<Link className="btn btn-primary" to="/interview/setup">New interview <ArrowRight size={17}/></Link>}/>
    <ErrorBox error={error} retry={reload}/>
    {loading ? <Loading/> : !data?.length ? <EmptyState icon={<CalendarDays size={27}/>} title="Your interview history starts here" description="Completed reports and sessions you can continue will appear in this space." action={<Link className="btn btn-primary" to="/interview/setup">Start an interview</Link>}/> : <><div className="history-toolbar"><span><Filter size={17}/> Show</span>{modes.map(mode => <button key={mode} onClick={() => setFilter(mode)} className={filter === mode ? 'active' : ''}>{mode}</button>)}</div><div className="history-list">{rows.map(row => <article key={row.id}><span className={`history-icon ${row.status}`} >{row.status === 'completed' ? <CheckCircle2 size={22}/> : <PlayCircle size={22}/>}</span><div className="history-main"><div><Pill tone={row.status === 'completed' ? 'green' : 'neutral'}>{row.status === 'completed' ? 'Completed' : 'In progress'}</Pill><span>{row.interview_type}</span></div><h2>{row.role}</h2><p><CalendarDays size={15}/>{formatDate(row.started_at)} <span>•</span> {row.difficulty || 'Intermediate'}</p></div><div className="history-score">{row.score == null ? <><strong>—</strong><small>No report yet</small></> : <><strong>{Math.round(row.score)}<small>/100</small></strong><small>Coaching score</small></>}</div><Link className="btn btn-secondary" to={row.status === 'completed' ? `/interview/report/${row.id}` : `/interview/live?id=${row.id}`}>{row.status === 'completed' ? 'Open report' : 'Continue'} <ArrowRight size={16}/></Link></article>)}</div>{!rows.length && <EmptyState title="No interviews match this filter" description="Choose another interview type to see your sessions."/>}</>}
    <div className="history-footnote"><Clock3 size={17}/><span>Only sessions from your account appear here. Unsaved transcript text is removed after the interview ends.</span></div>
  </Page>;
}
