import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Bookmark, BrainCircuit, ChevronRight, CircleHelp, Clock3, Headphones, Lightbulb, Mic, MicOff, RotateCcw, Send, Sparkles, Square, Volume2, VolumeX, X } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api, errorMessage, post } from '../services/api';
import type { Evaluation, Question, Session } from '../types';
import { Button, ErrorBox, Loading, MetricBar, Modal, Pill, formatTime } from '../components/ui';
import { useSpeech } from '../hooks/useSpeech';

export default function Live() {
  const [params] = useSearchParams();
  const id = params.get('id') || '';
  const navigate = useNavigate();
  const { settings, notify } = useApp();
  const [session, setSession] = useState<Session | null>(null);
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [elapsed, setElapsed] = useState(0);
  const [understand, setUnderstand] = useState<{ testing: string[]; framework: string[]; encouragement?: string } | null>(null);
  const [hint, setHint] = useState<{ level: number; label: string; hint: string; has_more: boolean } | null>(null);
  const [feedback, setFeedback] = useState<Evaluation | null>(null);
  const [lastQuestion, setLastQuestion] = useState<Question | null>(null);
  const [retryMode, setRetryMode] = useState(false);
  const [voiceOn, setVoiceOn] = useState(settings.voice_enabled);
  const [volume, setVolume] = useState(settings.volume);
  const [voiceUsed, setVoiceUsed] = useState(false);
  const answerStarted = useRef(Date.now());
  const autoSpoken = useRef('');
  const speech = useSpeech({ onTranscript: text => { setAnswer(text); setVoiceUsed(true); }, voiceEnabled: voiceOn, volume, microphoneId: settings.microphone_id });

  useEffect(() => {
    if (!id) { setError('This interview link is missing a session ID.'); setLoading(false); return; }
    api<Session>(`/interview/${encodeURIComponent(id)}`).then(data => {
      setSession(data);
      if (data.status === 'completed') navigate(`/interview/report/${data.id}`, { replace: true });
    }).catch(error => setError(errorMessage(error))).finally(() => setLoading(false));
  }, [id, navigate]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (session?.started_at) setElapsed(Math.max(0, Math.floor((Date.now() - new Date(session.started_at).getTime()) / 1000)));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [session?.started_at]);

  const current = session?.current_question || (session && session.current_index < session.questions.length ? session.questions[session.current_index] : undefined);
  const displayQuestion = retryMode && lastQuestion ? lastQuestion : current;
  useEffect(() => {
    setAnswer(''); setHint(null); setUnderstand(null); setVoiceUsed(false); answerStarted.current = Date.now();
  }, [displayQuestion?.id, retryMode]);
  useEffect(() => {
    if (displayQuestion && voiceOn && autoSpoken.current !== `${displayQuestion.id}-${retryMode}`) {
      autoSpoken.current = `${displayQuestion.id}-${retryMode}`;
      speech.speak(displayQuestion.question);
    }
  }, [displayQuestion?.id, retryMode, voiceOn]); // speech methods use current callback refs

  const answeredCount = useMemo(() => new Set((session?.answers || []).filter(item => !item.skipped).map(item => item.question_id)).size, [session?.answers]);
  const complete = Boolean(session && !current);

  async function requestUnderstanding() {
    if (!id || !current || retryMode) return;
    setError('');
    try { setUnderstand(await api(`/interview/${encodeURIComponent(id)}/understand`)); } catch (error) { setError(errorMessage(error)); }
  }
  async function requestHint() {
    if (!id || !current || retryMode) return;
    const next = Math.min(3, (hint?.level || 0) + 1);
    setError('');
    try { setHint(await post(`/interview/${encodeURIComponent(id)}/hint`, { level: next })); } catch (error) { setError(errorMessage(error)); }
  }
  async function submitAnswer() {
    if (!session || !displayQuestion || !answer.trim()) { setError('Type or speak an answer before submitting.'); return; }
    speech.stop(); speech.cancel(); setBusy(true); setError('');
    const path = retryMode ? 'retry' : 'answer';
    try {
      const result = await post<Session>(`/interview/${encodeURIComponent(session.id)}/${path}`, {
        answer: answer.trim(), duration_seconds: Math.max(1, (Date.now() - answerStarted.current) / 1000), input_mode: voiceUsed ? 'voice' : 'text',
      });
      setSession(result); setLastQuestion(displayQuestion); setFeedback(result.latest_evaluation || null); setRetryMode(false); setAnswer('');
      if (session.config.feedback_mode === 'interview') notify('Answer saved. Your feedback will appear in the final report.');
    } catch (error) { setError(errorMessage(error)); } finally { setBusy(false); }
  }
  async function skip() {
    if (!session || !current || retryMode) return;
    speech.stop(); setBusy(true); setError('');
    try { setSession(await post(`/interview/${encodeURIComponent(session.id)}/skip`)); setHint(null); setUnderstand(null); setAnswer(''); } catch (error) { setError(errorMessage(error)); } finally { setBusy(false); }
  }
  async function finish() {
    if (!session) return;
    speech.stop(); speech.cancel(); setBusy(true); setError('');
    try { await post(`/interview/${encodeURIComponent(session.id)}/finish`); navigate(`/interview/report/${session.id}`); } catch (error) { setError(errorMessage(error)); setBusy(false); }
  }
  async function saveQuestion() {
    if (!displayQuestion) return;
    try { await post('/questions/save', { question: displayQuestion, collection: 'Saved from interviews' }); notify('Question saved to your practice room.'); } catch (error) { setError(errorMessage(error)); }
  }

  if (loading) return <Loading/>;
  if (!session || !displayQuestion && !complete) return <div className="live-error"><ErrorBox error={error || 'This interview is unavailable.'}/><Button onClick={() => navigate('/interview/setup')}>Start a new interview</Button></div>;
  return <div className="live-page">
    <header className="live-header"><div><span className="live-dot"/><strong>{session.config.role}</strong><Pill tone="neutral">{session.config.difficulty}</Pill></div><div className="live-timer"><Clock3 size={17}/><span>Interview time</span><strong>{formatTime(elapsed)}</strong></div><Button variant="ghost" onClick={finish} busy={busy}><Square size={14}/> End interview</Button></header>
    <div className="live-progress"><span style={{ width: `${Math.min(100, (session.current_index / Math.max(1, session.questions.length)) * 100)}%` }}/></div>
    {complete ? <main className="completion-card"><span className="completion-icon"><Sparkles size={32}/></span><span className="eyebrow">INTERVIEW COMPLETE</span><h1>You showed up. That matters.</h1><p>You answered {answeredCount} of {session.questions.length} questions. Your report turns this practice into clear next steps.</p><Button busy={busy} onClick={finish}>See my coaching report <ChevronRight size={18}/></Button><small>Scores describe this practice session; they do not predict hiring outcomes.</small></main> : <main className="live-workspace">
      <section className="interviewer-stage">
        <div className={`ai-avatar ${speech.listening ? 'listening' : speech.speaking ? 'speaking' : busy ? 'thinking' : ''}`}><div className="avatar-halo halo-one"/><div className="avatar-halo halo-two"/><div className="avatar-core"><BrainCircuit size={38}/></div><span>{speech.listening ? 'Listening' : speech.speaking ? 'Speaking' : busy ? 'Thinking' : 'Ready'}</span></div>
        <div className="question-meta"><Pill>{retryMode ? 'Retry' : displayQuestion?.category}</Pill><span>Question {Math.min(session.current_index + (retryMode ? 0 : 1), session.questions.length)} of {session.questions.length}</span>{displayQuestion?.topic && <span>• {displayQuestion.topic}</span>}</div>
        <h1>{displayQuestion?.question}</h1>
        <div className="question-actions"><button onClick={() => speech.speak(displayQuestion?.question || '')}><Volume2 size={17}/> Replay question</button><button onClick={saveQuestion}><Bookmark size={17}/> Save question</button></div>
        {!retryMode && <div className="coach-tools"><button onClick={requestUnderstanding}><Lightbulb size={19}/><span><strong>Help me understand</strong><small>See what the question is testing</small></span></button><button onClick={requestHint}><CircleHelp size={19}/><span><strong>I don’t know</strong><small>{hint ? hint.has_more ? 'Show the next hint' : 'Final explanation shown' : 'Get a progressive hint'}</small></span></button></div>}
      </section>
      <section className="answer-panel">
        <div className="answer-panel-head"><div><span className={`input-status ${speech.listening ? 'active' : ''}`}/><strong>{speech.listening ? 'Listening…' : retryMode ? 'Build a stronger answer' : 'Your answer'}</strong></div><span>{answer.trim() ? `${answer.trim().split(/\s+/).length} words` : 'Take a breath'}</span></div>
        <textarea value={answer} onChange={event => { setAnswer(event.target.value); setVoiceUsed(false); }} placeholder="Speak naturally or type your answer here…" rows={7} aria-label="Your interview answer"/>
        {speech.error && <ErrorBox error={speech.error}/>}<ErrorBox error={error}/>
        <div className="answer-controls"><div className="voice-controls"><button className={`mic-button ${speech.listening ? 'recording' : ''}`} onClick={() => speech.listening ? speech.stop() : void speech.start()} disabled={!speech.supported || busy}>{speech.listening ? <MicOff size={21}/> : <Mic size={21}/>}<span>{speech.listening ? 'Stop listening' : speech.supported ? 'Speak answer' : 'Voice unavailable'}</span></button><button className="icon-btn" onClick={() => setVoiceOn(value => !value)} aria-label={voiceOn ? 'Turn spoken questions off' : 'Turn spoken questions on'}>{voiceOn ? <Headphones size={19}/> : <VolumeX size={19}/>}</button><input aria-label="Voice volume" type="range" min="0" max="1" step="0.05" value={volume} onChange={event => setVolume(Number(event.target.value))}/></div><Button busy={busy} disabled={!answer.trim()} onClick={submitAnswer}>{retryMode ? 'Submit retry' : 'Submit answer'} <Send size={17}/></Button></div>
        <div className="answer-footer">{retryMode ? <button onClick={() => { setRetryMode(false); setAnswer(''); }}><X size={15}/> Cancel retry</button> : <button disabled={busy} onClick={skip}>Skip this question</button>}<span>Audio is not stored. Voice recognition availability depends on your browser.</span></div>
      </section>
    </main>}
    {understand && <Modal title="Understand the question" onClose={() => setUnderstand(null)}><p className="modal-lead">The interviewer is checking:</p><ul className="check-list">{understand.testing.map(item => <li key={item}>✓ <span>{item}</span></li>)}</ul><h3>Suggested answer structure</h3><div className="framework-flow">{understand.framework.map((item, index) => <div key={`${item}-${index}`}><span>{index + 1}</span><strong>{item}</strong>{index < understand.framework.length - 1 && <ChevronRight size={17}/>}</div>)}</div><p className="coach-note"><Lightbulb size={17}/>{understand.encouragement}</p></Modal>}
    {hint && <Modal title={`Hint ${hint.level} · ${hint.label}`} onClose={() => setHint(null)}><div className="hint-card"><Lightbulb size={24}/><p>{hint.hint}</p></div>{hint.has_more && <Button variant="secondary" onClick={requestHint}>Show hint {hint.level + 1}</Button>}<p className="modal-caption">Use the hint to build your own answer. The full explanation appears only at level 3.</p></Modal>}
    {feedback && <aside className="feedback-drawer"><div className="feedback-head"><div><span className="eyebrow">ANSWER FEEDBACK</span><h2>Your coaching snapshot</h2></div><button className="icon-btn" onClick={() => setFeedback(null)} aria-label="Close feedback"><X size={20}/></button></div><div className="feedback-score"><strong>{Math.round(feedback.score)}<small>/100</small></strong><span>Approximate answer score</span></div><div className="compact-metrics">{['technical_accuracy', 'relevance', 'clarity', 'structure', 'completeness', 'communication'].map(name => <MetricBar key={name} label={name} value={(feedback as any)[name]}/>)}</div><div className="feedback-columns"><div><h3>What worked</h3><ul>{feedback.strengths.map(item => <li key={item}>✓ <span>{item}</span></li>)}</ul></div><div><h3>Improve next</h3><ul>{feedback.improvements.map(item => <li key={item}>→ <span>{item}</span></li>)}</ul></div></div>{(feedback as any).attempt_comparison && <div className="attempt-compare"><span>Previous <strong>{Math.round((feedback as any).attempt_comparison.previous_score)}</strong></span><ChevronRight size={17}/><span>Now <strong>{Math.round((feedback as any).attempt_comparison.current_score)}</strong></span><b>{(feedback as any).attempt_comparison.improvement >= 0 ? '+' : ''}{Math.round((feedback as any).attempt_comparison.improvement)}</b></div>}<p className="source-note">{(feedback as any).source_note || 'This is a coaching signal based on your answer content.'}</p><div className="feedback-buttons"><Button variant="secondary" onClick={() => { setRetryMode(true); setFeedback(null); setAnswer(''); }}><RotateCcw size={17}/> Try again</Button><Button onClick={() => setFeedback(null)}>Continue <ChevronRight size={17}/></Button></div></aside>}
  </div>;
}
