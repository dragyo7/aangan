import { useEffect, useRef, useState } from 'react';
import { Loader2, Mic, Square } from 'lucide-react';
import { api } from '../lib/api';
import { audioFilenameForMime } from '../lib/share';
import type { TranscribeResponse } from '../types/api';
import { Button } from './ui';

const MAX_SECONDS = 30;

interface VoiceRecorderProps {
  languageCode: string;
  consentGiven: boolean;
  onConsentChange: (checked: boolean) => void;
  onTranscribed: (result: {
    transcript: string;
    originalTranscript: string;
    durationSeconds: number;
    provider: string;
    languageCode: string;
  }) => void;
}

export function VoiceRecorder({
  languageCode,
  consentGiven,
  onConsentChange,
  onTranscribed,
}: VoiceRecorderProps) {
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const startTimeRef = useRef<number>(0);
  const cancelledRef = useRef<boolean>(false);

  const stopTracks = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  };

  useEffect(() => {
    return () => {
      cancelledRef.current = true;
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (recorderRef.current && recorderRef.current.state !== 'inactive') {
        recorderRef.current.stop();
      }
      stopTracks();
    };
  }, []);

  const stopRecording = (cancel = false) => {
    cancelledRef.current = cancel;
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop();
    }
    setRecording(false);
    if (cancel) {
      chunksRef.current = [];
      setElapsed(0);
      setStatusMessage('Recording discarded — nothing was uploaded.');
    }
  };

  const startRecording = async () => {
    setErrorMessage(null);
    setStatusMessage(null);
    if (!consentGiven) {
      setErrorMessage('Please confirm recording consent first.');
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setErrorMessage('Microphone recording is not supported in this browser. You can type your note instead.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };

      recorder.onstop = async () => {
        stopTracks();
        if (cancelledRef.current) {
          cancelledRef.current = false;
          chunksRef.current = [];
          return;
        }
        const duration = Math.min(MAX_SECONDS, Math.max(0.5, (Date.now() - startTimeRef.current) / 1000));
        const mime = recorder.mimeType || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type: mime });
        if (blob.size === 0) {
          setErrorMessage('Recording was empty. Please try again or type your note.');
          return;
        }
        setTranscribing(true);
        setStatusMessage('Sending short clip to Sarvam Saaras v4 for transcription...');
        try {
          const form = new FormData();
          form.append('file', blob, audioFilenameForMime('voice-note', mime));
          form.append('language_code', languageCode);
          form.append('consent_given', 'true');
          form.append('duration_seconds', duration.toFixed(1));
          const res = await api.post<TranscribeResponse>('/api/v1/voice/transcribe', form);
          if (res.available && res.transcript) {
            onTranscribed({
              transcript: res.transcript,
              originalTranscript: res.transcript,
              durationSeconds: duration,
              provider: res.provider,
              languageCode: res.language_code ?? languageCode,
            });
            setStatusMessage('Transcribed. Please review and edit before saving.');
          } else {
            setStatusMessage(null);
            setErrorMessage(
              res.notice ?? 'Transcription is currently unavailable. Please type your note below.'
            );
          }
        } catch (err) {
          setStatusMessage(null);
          setErrorMessage(
            err instanceof Error
              ? `${err.message} You can always type your note instead.`
              : 'Voice transcription failed. You can type your note instead.'
          );
        } finally {
          setTranscribing(false);
        }
      };

      startTimeRef.current = Date.now();
      setElapsed(0);
      setRecording(true);
      recorder.start();

      timerRef.current = window.setInterval(() => {
        const secs = Math.floor((Date.now() - startTimeRef.current) / 1000);
        setElapsed(secs);
        if (secs >= MAX_SECONDS) {
          stopRecording();
        }
      }, 250);
    } catch {
      stopTracks();
      setErrorMessage('Microphone access was denied or unavailable. Typing remains available below.');
    }
  };

  return (
    <div className="rounded-xl border border-line bg-courtyard/55 p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <label className="flex cursor-pointer items-start gap-2 text-xs text-ink-muted">
          <input
            type="checkbox"
            checked={consentGiven}
            onChange={(e) => onConsentChange(e.target.checked)}
            className="mt-0.5 h-4 w-4 accent-[#2f5a45]"
          />
          <span>
            I consent to record a short voice note (max 30s) and send it for transcription.
          </span>
        </label>

        {recording ? (
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-clay-red-soft px-2.5 py-1 text-xs font-medium text-clay-red">
              <span className="aangan-record-dot h-2 w-2 rounded-full bg-clay-red" aria-hidden="true" />
              Recording
            </span>
            <Button variant="ghost" size="sm" onClick={() => stopRecording(true)}>
              Discard
            </Button>
            <Button variant="danger" size="sm" onClick={() => stopRecording(false)}>
              <Square className="h-3.5 w-3.5 fill-current" />
              Stop ({elapsed}s / {MAX_SECONDS}s)
            </Button>
          </div>
        ) : (
          <Button
            variant="outline"
            size="sm"
            onClick={startRecording}
            disabled={transcribing || !consentGiven}
          >
            {transcribing ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Mic className="h-3.5 w-3.5 text-terracotta" />
            )}
            {transcribing ? 'Transcribing...' : 'Record voice note (≤30s)'}
          </Button>
        )}
      </div>

      {statusMessage && (
        <p role="status" aria-live="polite" className="mt-2 text-xs text-tulsi">
          {statusMessage}
        </p>
      )}
      {errorMessage && (
        <p role="alert" className="mt-2 text-xs text-clay-red">
          {errorMessage}
        </p>
      )}
    </div>
  );
}
