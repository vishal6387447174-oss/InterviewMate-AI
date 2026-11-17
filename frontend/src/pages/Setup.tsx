import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { AudioLines, BrainCircuit, BriefcaseBusiness, ChevronRight, Clock3, Code2, FileText, GraduationCap, MessageCircle, ShieldCheck, Sparkles } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api, errorMessage, post } from '../services/api';
import type { InterviewConfig } from '../types';
import { Button, ErrorBox, Loading, Page, PageHeading, Toggle } from '../components/ui';

const modeDetails = [
  { id: 'HR', icon: MessageCircle, title: 'HR & behavioral', text: 'Practice stories, motivation, strengths, and workplace situations.' },
  { id: 'Technical', icon: BrainCircuit, title: 'Technical', text: 'Explain concepts clearly and handle deeper follow-up questions.' },
  { id: 'Coding', icon: Code2, title: 'Coding', text: 'Talk through an approach, complexity, edge cases, and optimization.' },
  { id: 'Resume', icon: FileText, title: 'Resume deep dive', text: 'Answer questions grounded in the resume you upload.' },
  { id: 'Full Mock', icon: BriefcaseBusiness, title: 'Full mock', text: 'Combine introductions, projects, HR, technical, and problem solving.' },
];

type ConfigData = { roles: string[]; topics: string[]; difficulties: string[]; company_styles: string[]; ai: { mode: string; message: string } };
type Resume = { id: string; filename: string; saved: boolean };

export default function Setup() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { settings } = useApp();
  const [meta, setMeta] = useState<ConfigData | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const initialType = modeDetails.some(mode => mode.id === params.get('type')) ? params.get('type')! : 'Full Mock';
  const [form, setForm] = useState<InterviewConfig>({
    interview_type: initialType, role: 'Software Engineer Intern', difficulty: 'Intermediate', topics: ['OOP', 'Python', 'DSA'],
    question_count: params.get('quick') ? 3 : 5, duration_minutes: params.get('quick') ? 5 : 15, company_style: 'General Campus Placement', voice_enabled: settings.voice_enabled,
    feedback_mode: 'practice', save_transcript: settings.save_transcript, question_id: params.get('question') || undefined, resume_id: params.get('resume') || undefined,
  });

  useEffect(() => {
    Promise.all([api<ConfigData>('/config'), api<Resume[]>('/resume')])
      .then(([config, resumeData]) => { setMeta(config); setResumes(resumeData); setForm(current => ({ ...current, role: config.roles[0] || current.role })); })
      .catch(error => setError(errorMessage(error))).finally(() => setLoading(false));
  }, []);

  const needsTopics = form.interview_type === 'Technical' || form.interview_type === 'Full Mock';
  const needsResume = form.interview_type === 'Resume';
  const selectedResumeAvailable = useMemo(() => resumes.some(resume => resume.id === form.resume_id), [resumes, form.resume_id]);
  function patch(values: Partial<InterviewConfig>) { setForm(current => ({ ...current, ...values })); }
  function toggleTopic(topic: string) { patch({ topics: form.topics.includes(topic) ? form.topics.filter(item => item !== topic) : [...form.topics, topic] }); }

  async function start() {
    setError('');
    if (needsTopics && !form.topics.length) { setError('Choose at least one technical topic.'); return; }
    if (needsResume && (!form.resume_id || !selectedResumeAvailable)) { setError('Choose a resume, or upload one from My resume first.'); return; }
    setBusy(true);
    try {
      const session = await post<{ id: string }>('/interview/create', form);
      navigate(`/interview/live?id=${encodeURIComponent(session.id)}`);
    } catch (error) { setError(errorMessage(error)); } finally { setBusy(false); }
  }

  if (loading) return <Page><Loading/></Page>;
  return <Page>
    <PageHeading eyebrow="DESIGN YOUR PRACTICE" title="What would you like to prepare for?" description="Set the scene. Your coach will adapt each question to your choices."/>
    <ErrorBox error={error}/>
    <div className="setup-layout">
      <div className="setup-main">
        <section className="form-section">
          <div className="form-section-title"><span>1</span><div><h2>Choose an interview</h2><p>Each format develops a different part of your story.</p></div></div>
          <div className="interview-type-grid">{modeDetails.map(({ id, icon: Icon, title, text }) => <button key={id} type="button" className={`choice-card ${form.interview_type === id ? 'selected' : ''}`} onClick={() => patch({ interview_type: id })}><span className="choice-icon"><Icon size={21}/></span><span><strong>{title}</strong><small>{text}</small></span>{form.interview_type === id && <span className="choice-check">✓</span>}</button>)}</div>
        </section>
        <section className="form-section">
          <div className="form-section-title"><span>2</span><div><h2>Shape the role</h2><p>Use a practice style inspired by common public interview patterns.</p></div></div>
          <div className="field-grid three"><label>Target role<select value={form.role} onChange={event => patch({ role: event.target.value })}>{meta?.roles.map(role => <option key={role}>{role}</option>)}</select></label><label>Difficulty<select value={form.difficulty} onChange={event => patch({ difficulty: event.target.value })}>{meta?.difficulties.map(item => <option key={item}>{item}</option>)}</select></label><label>Company style<select value={form.company_style} onChange={event => patch({ company_style: event.target.value })}>{meta?.company_styles.map(item => <option key={item}>{item}</option>)}</select></label></div>
          {needsTopics && <div className="topics-field"><span className="field-label">Technical topics</span><div className="topic-chips">{meta?.topics.map(topic => <button type="button" key={topic} onClick={() => toggleTopic(topic)} className={form.topics.includes(topic) ? 'selected' : ''}>{topic}</button>)}</div></div>}
          {(needsResume || form.interview_type === 'Full Mock') && <label className="resume-select">Resume <select value={form.resume_id || ''} onChange={event => patch({ resume_id: event.target.value || undefined })}><option value="">{needsResume ? 'Choose a resume' : 'No resume — use general questions'}</option>{resumes.map(resume => <option value={resume.id} key={resume.id}>{resume.filename}{resume.saved ? '' : ' (temporary)'}</option>)}</select>{!resumes.length && <small>No resume available. <button type="button" className="inline-button" onClick={() => navigate('/resume')}>Upload a PDF</button></small>}</label>}
        </section>
        <section className="form-section">
          <div className="form-section-title"><span>3</span><div><h2>Choose your pace</h2><p>There is no automatic failure when time runs out unless timed practice is enabled.</p></div></div>
          <div className="field-grid"><label>Questions<select value={form.question_count} onChange={event => patch({ question_count: Number(event.target.value) })}>{[3, 5, 8, 10, 15, 20].map(count => <option key={count} value={count}>{count} questions</option>)}</select></label><label>Session guide<select value={form.duration_minutes} onChange={event => patch({ duration_minutes: Number(event.target.value) })}>{[5, 10, 15, 20, 30, 45, 60].map(duration => <option key={duration} value={duration}>{duration} minutes</option>)}</select></label></div>
          <div className="feedback-choice"><button type="button" className={form.feedback_mode === 'practice' ? 'selected' : ''} onClick={() => patch({ feedback_mode: 'practice' })}><GraduationCap size={21}/><span><strong>Practice mode</strong><small>See feedback after each answer and retry while it is fresh.</small></span></button><button type="button" className={form.feedback_mode === 'interview' ? 'selected' : ''} onClick={() => patch({ feedback_mode: 'interview' })}><Clock3 size={21}/><span><strong>Interview mode</strong><small>Keep the flow realistic and review all feedback at the end.</small></span></button></div>
          <div className="toggle-stack"><Toggle checked={form.voice_enabled} onChange={value => patch({ voice_enabled: value })} label="Spoken questions" description="Use your browser’s voice output. Every question remains visible."/><Toggle checked={form.save_transcript} onChange={value => patch({ save_transcript: value })} label="Save answer transcripts" description="Off by default. Microphone audio is never stored by InterviewMate."/></div>
        </section>
      </div>
      <aside className="setup-summary card"><span className="summary-spark"><Sparkles size={22}/></span><span className="eyebrow">YOUR SESSION</span><h2>{form.role}</h2><dl><div><dt>Format</dt><dd>{form.interview_type}</dd></div><div><dt>Level</dt><dd>{form.difficulty}</dd></div><div><dt>Length</dt><dd>{form.question_count} questions</dd></div><div><dt>Feedback</dt><dd>{form.feedback_mode === 'practice' ? 'After each answer' : 'At the end'}</dd></div></dl><div className="summary-note"><ShieldCheck size={17}/><span>{meta?.ai?.mode === 'ai' ? meta.ai.message : 'Works offline with a local question bank and approximate coaching rubric.'}</span></div><Button className="full-width" busy={busy} onClick={start}>Meet your interviewer <ChevronRight size={18}/></Button><small>For preparation before an interview and reflection afterward.</small></aside>
    </div>
  </Page>;
}
