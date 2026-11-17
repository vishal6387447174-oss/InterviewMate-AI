import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bookmark, BrainCircuit, Clock3, Code2, FileText, Lightbulb, MessageCircle, Mic2, Sparkles, Trash2, Zap } from 'lucide-react';
import { api, errorMessage } from '../services/api';
import { useResource } from '../hooks/useResource';
import { EmptyState, ErrorBox, Loading, Page, PageHeading, Pill, SectionTitle } from '../components/ui';

const quick = [
  { title: '5-minute warm-up', text: 'Three mixed questions to get your thoughts moving.', icon: Clock3, query: 'type=Full%20Mock&quick=1' },
  { title: 'Tell me about yourself', text: 'Shape a concise introduction that fits the role.', icon: Mic2, query: 'type=HR&quick=1' },
  { title: 'HR quick practice', text: 'Turn your real experiences into clear stories.', icon: MessageCircle, query: 'type=HR' },
  { title: 'Technical quick practice', text: 'Explain core concepts and their trade-offs.', icon: BrainCircuit, query: 'type=Technical' },
  { title: 'Project explanation', text: 'Practice ownership, technical choices, and results.', icon: FileText, query: 'type=Resume' },
  { title: 'Coding conversation', text: 'Reason about approach, complexity, and edge cases.', icon: Code2, query: 'type=Coding' },
];

export default function Practice() {
  const { data: saved, loading, error, reload } = useResource<any[]>('/questions/saved');
  const { data: dashboard } = useResource<any>('/dashboard');
  const [filter, setFilter] = useState('All');
  const [actionError, setActionError] = useState('');
  const collections = useMemo(() => ['All', ...Array.from(new Set((saved || []).map(item => item.collection)))], [saved]);
  const visible = (saved || []).filter(item => filter === 'All' || item.collection === filter);
  async function remove(id: string) { setActionError(''); try { await api(`/questions/saved/${encodeURIComponent(id)}`, { method: 'DELETE' }); await reload(); } catch (error) { setActionError(errorMessage(error)); } }
  return <Page>
    <PageHeading eyebrow="PRACTICE ROOM" title="Choose one small thing to improve." description="Short sessions count. Pick a format, answer in your own words, then try again." action={<Link className="btn btn-primary" to="/interview/setup">Custom interview <ArrowRight size={17}/></Link>}/>
    <ErrorBox error={error || actionError}/>
    <section className="quick-practice"><SectionTitle title="Quick practice" subtitle="Start with a focused conversation."/><div className="quick-grid">{quick.map(({ title, text, icon: Icon, query }, index) => <Link to={`/interview/setup?${query}`} key={title} className={`quick-card color-${index}`}><span><Icon size={22}/></span><div><h3>{title}</h3><p>{text}</p></div><ArrowRight size={18}/></Link>)}</div></section>
    <section className="daily-practice"><div><span className="daily-bulb"><Lightbulb size={23}/></span><span className="eyebrow">QUESTION OF THE DAY</span><h2>{dashboard?.daily_question?.question || 'What is one project decision you would make differently today?'}</h2><p>Pause, structure your thoughts, and give it a try.</p></div><Link className="btn btn-lime" to={`/interview/setup?type=${dashboard?.daily_question?.category === 'HR' ? 'HR' : 'Technical'}`}>Answer now <ArrowRight size={17}/></Link></section>
    <section className="saved-section"><SectionTitle title="Saved questions" subtitle="Build collections around the questions you want to revisit." action={saved?.length ? <Pill tone="neutral">{saved.length} saved</Pill> : undefined}/>{loading ? <Loading/> : !saved?.length ? <EmptyState icon={<Bookmark size={25}/>} title="Your saved questions will live here" description="During an interview, select Save question. Return here whenever you want to practice it again." action={<Link className="btn btn-secondary" to="/interview/setup">Find a question</Link>}/> : <><div className="collection-tabs">{collections.map(name => <button key={name} className={filter === name ? 'active' : ''} onClick={() => setFilter(name)}>{name}</button>)}</div><div className="saved-list">{visible.map(item => <article key={item.id}><span className="saved-bookmark"><Bookmark size={18}/></span><div><small>{item.collection} · {item.question.category}{item.question.topic ? ` · ${item.question.topic}` : ''}</small><h3>{item.question.question}</h3><div><Pill>{item.question.difficulty}</Pill><Link to={`/interview/setup?type=${encodeURIComponent(item.question.category === 'HR' ? 'HR' : item.question.category === 'Coding' ? 'Coding' : 'Technical')}&question=${encodeURIComponent(item.id)}`}><Zap size={15}/> Practice now</Link></div></div><button className="icon-btn danger" onClick={() => void remove(item.id)} aria-label="Remove saved question"><Trash2 size={17}/></button></article>)}</div></>}</section>
    <div className="practice-principle"><Sparkles size={20}/><p><strong>Your answer should still sound like you.</strong> Frameworks organize your thinking; they are not scripts to memorize.</p></div>
  </Page>;
}
