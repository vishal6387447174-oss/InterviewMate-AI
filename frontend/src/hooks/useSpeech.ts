import { useCallback, useEffect, useRef, useState } from 'react';

type RecognitionResult = { isFinal: boolean; 0: { transcript: string } };
type Recognition = {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: { results: ArrayLike<RecognitionResult> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onstart: (() => void) | null;
  onend: (() => void) | null;
  start: (track?: MediaStreamTrack) => void;
  stop: () => void;
  abort: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
type Options = {
  onTranscript: (text: string) => void;
  voiceEnabled: boolean;
  volume: number;
  microphoneId?: string;
};

const errorMessages: Record<string, string> = {
  'not-allowed': 'Microphone access was denied. Allow it in your browser settings, or type your answer.',
  'service-not-allowed': 'Your browser’s speech service is unavailable. You can type your answer.',
  'audio-capture': 'No working microphone was found. Check your device or type your answer.',
  'network': 'The speech service could not connect. Check your connection or type your answer.',
  'no-speech': 'No speech was detected. Try again when you are ready, or type your answer.',
  'language-not-supported': 'English speech recognition is unavailable in this browser. Please type your answer.',
};

/** Audio is never recorded or stored by this hook. Browser recognition may use its vendor’s servers. */
export function useSpeech({ onTranscript, voiceEnabled, volume, microphoneId }: Options) {
  const browser = typeof window !== 'undefined' ? window as SpeechWindow : undefined;
  const RecognitionConstructor = browser?.SpeechRecognition ?? browser?.webkitSpeechRecognition;
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [transcript, setTranscript] = useState('');
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const recognition = useRef<Recognition | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const callback = useRef(onTranscript);
  const mounted = useRef(true);
  const generation = useRef(0);
  const utterance = useRef<SpeechSynthesisUtterance | null>(null);
  callback.current = onTranscript;

  // Audio-track input has no feature-detection API; use a conservative compatibility guard.
  // https://github.com/mdn/browser-compat-data/blob/main/api/SpeechRecognition.json
  const chromeVersion = Number(browser?.navigator.userAgent.match(/(?:Chrome|Chromium)\/(\d+)/)?.[1] ?? 0);
  const deviceSelectionSupported = chromeVersion >= 135 && !/Android|iPhone|iPad/.test(browser?.navigator.userAgent ?? '');

  const releaseStream = useCallback(() => {
    stream.current?.getTracks().forEach(track => track.stop());
    stream.current = null;
  }, []);

  const refreshDevices = useCallback(async () => {
    if (!navigator.mediaDevices?.enumerateDevices) {
      setError('Microphone selection is unavailable in this browser. Text input is always available.');
      return;
    }
    try {
      // Listing devices never opens a microphone or asks for recording permission.
      const available = await navigator.mediaDevices.enumerateDevices();
      if (mounted.current) setDevices(available.filter(device => device.kind === 'audioinput'));
    } catch {
      if (mounted.current) setError('Could not list microphones. Check browser permissions.');
    }
  }, []);

  const cancel = useCallback(() => {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    utterance.current = null;
    if (mounted.current) setSpeaking(false);
  }, []);

  const stop = useCallback(() => {
    generation.current += 1;
    try { recognition.current?.stop(); } catch { /* Already stopped. */ }
    releaseStream();
    if (mounted.current) setListening(false);
  }, [releaseStream]);

  const start = useCallback(async () => {
    if (!RecognitionConstructor) {
      setError('Speech recognition is unavailable in this browser. Please type your answer.');
      return;
    }
    if (recognition.current || !mounted.current) return;
    if (!window.isSecureContext) {
      setError('Voice input needs HTTPS or localhost. You can still type your answer.');
      return;
    }
    if (microphoneId && microphoneId !== 'default' && !deviceSelectionSupported) {
      setError('This browser cannot use a selected microphone for speech recognition. Select the browser default, or use desktop Chrome 135 or newer.');
      return;
    }
    const run = ++generation.current;
    cancel();
    setError(null);
    setTranscript('');
    const instance = new RecognitionConstructor();
    recognition.current = instance;
    instance.continuous = true;
    instance.interimResults = true;
    instance.lang = 'en-IN';
    instance.onstart = () => { if (mounted.current && generation.current === run) setListening(true); };
    instance.onresult = (event) => {
      if (!mounted.current) return;
      const text = Array.from(event.results).map(result => result[0].transcript).join(' ').trim();
      setTranscript(text);
      callback.current(text);
    };
    instance.onerror = event => {
      if (mounted.current && event.error !== 'aborted') setError(errorMessages[event.error] ?? 'Voice input stopped. Try again or type your answer.');
      releaseStream();
      if (mounted.current) setListening(false);
    };
    instance.onend = () => {
      if (recognition.current === instance) recognition.current = null;
      releaseStream();
      if (mounted.current) setListening(false);
    };
    try {
      if (microphoneId && microphoneId !== 'default') {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('unavailable');
        const media = await navigator.mediaDevices.getUserMedia({ audio: { deviceId: { exact: microphoneId } }, video: false });
        if (!mounted.current || generation.current !== run) {
          media.getTracks().forEach(track => track.stop());
          recognition.current = null;
          return;
        }
        stream.current = media;
        instance.start(media.getAudioTracks()[0]);
      } else {
        instance.start();
      }
      void refreshDevices();
    } catch (cause) {
      releaseStream();
      recognition.current = null;
      if (mounted.current) {
        setListening(false);
        setError(cause instanceof DOMException && cause.name === 'NotAllowedError'
          ? errorMessages['not-allowed']
          : 'The microphone could not start. Check the selected device and permissions, or type your answer.');
      }
    }
  }, [RecognitionConstructor, microphoneId, deviceSelectionSupported, cancel, refreshDevices, releaseStream]);

  const speak = useCallback((text: string) => {
    if (!voiceEnabled || !text.trim()) return;
    if (!('speechSynthesis' in window)) {
      setError('Spoken responses are unavailable in this browser. Read the question on screen.');
      return;
    }
    stop();
    cancel();
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = 'en-IN';
    speech.rate = 0.96;
    speech.volume = Math.min(1, Math.max(0, volume > 1 ? volume / 100 : volume));
    speech.onstart = () => { if (mounted.current) setSpeaking(true); };
    speech.onend = () => { if (mounted.current) setSpeaking(false); };
    speech.onerror = event => {
      if (!mounted.current) return;
      setSpeaking(false);
      if (event.error !== 'canceled' && event.error !== 'interrupted') setError('Audio playback is unavailable. The question is shown on screen.');
    };
    utterance.current = speech;
    window.speechSynthesis.speak(speech);
  }, [voiceEnabled, volume, stop, cancel]);

  useEffect(() => { if (!voiceEnabled) cancel(); }, [voiceEnabled, cancel]);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      generation.current += 1;
      if (recognition.current) {
        recognition.current.onresult = null;
        recognition.current.onend = null;
        recognition.current.onerror = null;
        recognition.current.abort();
        recognition.current = null;
      }
      releaseStream();
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    };
  }, [releaseStream]);

  return { supported: Boolean(RecognitionConstructor), listening, speaking, error, transcript, start, stop, speak, cancel, devices, refreshDevices, deviceSelectionSupported };
}
