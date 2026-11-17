import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, FileSearch, FileText, LockKeyhole, Sparkles, Trash2, UploadCloud } from 'lucide-react';
import { api, errorMessage } from '../services/api';
import { useResource } from '../hooks/useResource';
import { Button, EmptyState, ErrorBox, Loading, Page, PageHeading, Pill, SectionTitle } from '../components/ui';

type ResumeData = { id: string; filename: string; saved: boolean; skills: string[]; technologies: string[]; education: string[]; projects: string[]; experience: string[]; certifications: string[]; extraction_note?: string };
export default function ResumePage() {
  const { data, loading, error, reload } = useResource<ResumeData[]>('/resume');
  const [selected, setSelected] = useState<ResumeData | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [save, setSave] = useState(false);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');
  const input = useRef<HTMLInputElement>(null);
  async function upload() {
    if (!file) { setActionError('Choose a PDF resume first.'); return; }
    const body = new FormData(); body.append('file', file); body.append('save', String(save));
    setBusy(true); setActionError('');
    try { const result = await api<ResumeData>('/resume/upload', { method: 'POST', body }); setSelected(result); setFile(null); if (input.current) input.current.value = ''; await reload(); }
    catch (error) { setActionError(errorMessage(error)); } finally { setBusy(false); }
  }
  async function remove(id: string) { setActionError(''); try { await api(`/resume/${encodeURIComponent(id)}`, { method: 'DELETE' }); if (selected?.id === id) setSelected(null); await reload(); } catch (error) { setActionError(errorMessage(error)); } }
  const resumes = data || [];
  return <Page>
    <PageHeading eyebrow="YOUR EXPERIENCE" title="Turn your resume into a conversation." description="Review what we can safely extract, then practice explaining the work behind each line."/>
    <ErrorBox error={error || actionError}/>
    <div className="privacy-banner"><LockKeyhole size={20}/><div><strong>You choose what stays.</strong><p>Temporary uploads remain only in server memory for up to 24 hours and disappear on restart. InterviewMate never stores the PDF file itself. Select Save extracted details only if you want to keep the parsed text in your account.</p></div></div>
    <div className="resume-layout"><section className="upload-card card"><span className="upload-icon"><UploadCloud size={28}/></span><h2>Upload a resume</h2><p>Text-based PDF · up to 5 MB · 15 pages or fewer</p><button className="file-drop" onClick={() => input.current?.click()} type="button"><FileText size={24}/><span>{file ? file.name : 'Choose a PDF from your device'}</span><small>{file ? `${Math.round(file.size / 1024)} KB` : 'Scanned image-only PDFs need OCR first'}</small></button><input ref={input} hidden type="file" accept="application/pdf,.pdf" onChange={event => setFile(event.target.files?.[0] || null)}/><label className="checkbox-row"><input type="checkbox" checked={save} onChange={event => setSave(event.target.checked)}/><span><strong>Save extracted details to my account</strong><small>Off means the parsed content is temporary and kept only in memory.</small></span></label><Button className="full-width" busy={busy} disabled={!file} onClick={upload}>Analyze resume</Button></section><section className="resume-library card"><SectionTitle title="Your resumes" subtitle="Choose one to review or use in an interview."/>{loading ? <Loading/> : !resumes.length ? <EmptyState icon={<FileSearch size={25}/>} title="No resume uploaded yet" description="Upload a text-based PDF and check the extracted details before practicing."/> : <div className="resume-list">{resumes.map(item => <article className={selected?.id === item.id ? 'selected' : ''} key={item.id} onClick={() => setSelected(item)}><span><FileText size={21}/></span><div><strong>{item.filename}</strong><small>{item.saved ? 'Saved to your account' : 'Temporary · expires within 24 hours'}</small></div><Pill tone={item.saved ? 'green' : 'neutral'}>{item.saved ? 'Saved' : 'Temporary'}</Pill><button className="icon-btn danger" onClick={event => { event.stopPropagation(); void remove(item.id); }} aria-label={`Delete ${item.filename}`}><Trash2 size={16}/></button></article>)}</div>}</section></div>
    {selected && <section className="extraction-card card"><div className="section-heading"><div><span className="eyebrow">REVIEW THE EXTRACTION</span><h2>{selected.filename}</h2><p>{selected.extraction_note || 'Review the results before starting resume-based practice.'}</p></div><Link className="btn btn-primary" to={`/interview/setup?type=Resume&resume=${encodeURIComponent(selected.id)}`}>Practice with this resume</Link></div><div className="extraction-grid"><Extraction title="Skills & technologies" values={Array.from(new Set([...(selected.skills || []), ...(selected.technologies || [])]))}/><Extraction title="Projects" values={selected.projects}/><Extraction title="Experience & internships" values={selected.experience}/><Extraction title="Education" values={selected.education}/><Extraction title="Certifications" values={selected.certifications}/></div><p className="extraction-grounding"><CheckCircle2 size={17}/>Questions use only the details shown here. InterviewMate does not invent experience that is not in your resume or answers.</p></section>}
  </Page>;
}
function Extraction({ title, values = [] }: { title: string; values?: string[] }) { return <article><h3>{title}</h3>{values.length ? <ul>{values.slice(0, 12).map((value, index) => <li key={`${value}-${index}`}>{value}</li>)}</ul> : <p>Nothing confidently extracted.</p>}</article>; }
