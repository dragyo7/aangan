import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useParams } from 'react-router-dom';
import { AnimatePresence, motion } from 'motion/react';
import { CheckCircle2, Heart, Mic, PhoneCall, Smile, Square, Volume2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import { elderText } from '../lib/elderText';
import { audioFilenameForMime } from '../lib/share';
import type {
  ElderResponseType,
  PublicElderView,
  SynthesizeResponse,
  TranscribeResponse,
} from '../types/api';
import {
  AANGAN_EASE,
  AudioBars,
  SuccessBloom,
  TactilePress,
  VoicePulseRing,
} from '../components/MotionPrimitives';

const MAX_ELDER_VOICE_SECONDS = 15;

export function ElderViewPage() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<PublicElderView | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [replyError, setReplyError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [playing, setPlaying] = useState(false);
  const [playNote, setPlayNote] = useState<string | null>(null);
  const [replyText, setReplyText] = useState('');
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  // Consented <=15s elder voice-to-text reply (RAM-only on server)
  const [recording, setRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const [transcribing, setTranscribing] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<number | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const mountedRef = useRef(true);

  const t = elderText(data?.language_code);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      audioRef.current?.pause();
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (recorderRef.current && recorderRef.current.state !== 'inactive') {
        recorderRef.current.stop();
      }
      streamRef.current?.getTracks().forEach((tr) => tr.stop());
    };
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const view = await api.get<PublicElderView>(
          `/api/v1/elder-links/public/${encodeURIComponent(token ?? '')}`,
          { auth: false }
        );
        if (active) setData(view);
      } catch (err) {
        if (active) {
          setLoadError(
            err instanceof ApiError
              ? err.message
              : 'This link could not be opened. Please ask your family member to send a fresh link.'
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [token]);

  const stopListening = () => {
    audioRef.current?.pause();
    audioRef.current = null;
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    setPlaying(false);
  };

  const handleListen = async () => {
    if (!data || !token) return;
    if (playing) {
      stopListening();
      return;
    }
    setPlaying(true);
    setPlayNote(null);
    try {
      const tts = await api.post<SynthesizeResponse>(
        `/api/v1/elder-links/public/${encodeURIComponent(token)}/tts`,
        { language_code: data.language_code },
        { auth: false }
      );
      if (tts.available && tts.audio_base64) {
        const audio = new Audio(`data:${tts.mime_type};base64,${tts.audio_base64}`);
        audioRef.current = audio;
        audio.onended = () => setPlaying(false);
        audio.onerror = () => setPlaying(false);
        await audio.play();
        setPlayNote(t.playing);
        return;
      }
    } catch {
      // Fall through cleanly to browser speech synthesis
    }

    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(data.display_message);
      utter.lang = data.language_code;
      utter.rate = 0.88;
      utter.onend = () => setPlaying(false);
      utter.onerror = () => setPlaying(false);
      window.speechSynthesis.speak(utter);
      setPlayNote(t.deviceVoice);
    } else {
      setPlaying(false);
      setPlayNote(t.noVoice);
    }
  };

  const cleanupRecording = () => {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    streamRef.current?.getTracks().forEach((tr) => tr.stop());
    streamRef.current = null;
    recorderRef.current = null;
    setRecording(false);
  };

  const handleVoiceReply = async () => {
    if (!token || transcribing) return;
    if (recording && recorderRef.current) {
      recorderRef.current.stop();
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setVoiceNote(t.speakFallback);
      return;
    }

    setVoiceNote(null);
    setReplyError(null);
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
        const mime = recorder.mimeType || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type: mime });
        cleanupRecording();
        if (!mountedRef.current || blob.size === 0) return;

        setTranscribing(true);
        setVoiceNote(t.speakWorking);
        try {
          const form = new FormData();
          form.append('file', blob, audioFilenameForMime('elder-reply', mime));
          form.append('consent_given', 'true');
          const res = await api.post<TranscribeResponse>(
            `/api/v1/elder-links/public/${encodeURIComponent(token)}/transcribe`,
            form,
            { auth: false }
          );
          if (!mountedRef.current) return;
          if (res.available && res.transcript?.trim()) {
            setReplyText((prev) =>
              prev.trim() ? `${prev.trim()} ${res.transcript!.trim()}` : res.transcript!.trim()
            );
            setVoiceNote(null);
          } else {
            setVoiceNote(t.speakFallback);
          }
        } catch (err) {
          if (!mountedRef.current) return;
          if (err instanceof ApiError && err.status === 410) {
            setLoadError(err.message);
          } else {
            setVoiceNote(t.speakFallback);
          }
        } finally {
          if (mountedRef.current) setTranscribing(false);
        }
      };

      recorder.start();
      setRecording(true);
      setRecordSeconds(0);
      timerRef.current = window.setInterval(() => {
        setRecordSeconds((prev) => {
          const next = prev + 1;
          if (next >= MAX_ELDER_VOICE_SECONDS && recorderRef.current?.state === 'recording') {
            recorderRef.current.stop();
          }
          return next;
        });
      }, 1000);
    } catch {
      cleanupRecording();
      setVoiceNote(t.speakFallback);
    }
  };

  const sendReply = async (responseType: ElderResponseType, customText?: string) => {
    if (!token) return;
    setSending(true);
    setReplyError(null);
    setSentMessage(null);
    try {
      await api.post(
        `/api/v1/elder-links/public/${encodeURIComponent(token)}/reply`,
        {
          response_type: responseType,
          message: customText?.trim() || undefined,
        },
        { auth: false }
      );
      setSentMessage(t.sent);
      setReplyText('');
    } catch (err) {
      if (err instanceof ApiError && err.status === 410) {
        setLoadError(err.message);
      } else {
        setReplyError(t.failed);
      }
    } finally {
      setSending(false);
    }
  };

  const handleTextReply = (e: FormEvent) => {
    e.preventDefault();
    if (!replyText.trim()) return;
    void sendReply('message', replyText);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#faf7f1] p-6 text-xl text-[#1f2420]">
        Loading your message... आपका संदेश खुल रहा है...
      </div>
    );
  }

  if (loadError || !data) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#faf7f1] px-5 py-10 text-[#1f2420]">
        <motion.div
          role="alert"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: AANGAN_EASE }}
          className="w-full max-w-lg rounded-3xl border-2 border-[#cfc6b6] bg-white p-8 text-center shadow-sm"
        >
          <img src="/favicon.svg" alt="Aangan" className="mx-auto mb-4 h-12 w-12 rounded-2xl" />
          <h1 className="font-display text-3xl font-semibold text-[#1f2420] sm:text-4xl">
            This family link has ended
          </h1>
          <p className="mt-4 text-xl leading-relaxed text-[#434c44]">
            Don’t worry—nothing is wrong with your phone. Family links expire automatically to keep
            messages private.
          </p>
          <p className="mt-4 rounded-2xl bg-[#f3ede2] p-4 text-lg font-medium text-[#1f2420]">
            Please call your family member or ask them on WhatsApp to send a fresh link.
          </p>
          <p className="mt-4 text-base text-[#535c54]">
            यह पारिवारिक लिंक समाप्त हो गया है। कृपया अपने परिवार से नया लिंक भेजने के लिए कहें।
          </p>
        </motion.div>
      </main>
    );
  }

  return (
    <main
      lang={data.language_code}
      className="flex min-h-screen flex-col items-center justify-center bg-[#faf7f1] px-5 py-10 text-[#1f2420]"
    >
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.28, ease: AANGAN_EASE }}
        className="w-full max-w-xl space-y-8"
      >
        <header className="text-center">
          <p className="text-lg font-semibold uppercase tracking-wide text-[#2f5a45]">
            {t.from(data.sender_display_name)}
          </p>
          <h1 className="font-display mt-2 text-4xl font-semibold sm:text-5xl">
            {t.greeting(data.relative_first_name)}
          </h1>
        </header>

        {/* High-contrast message card */}
        <section className="rounded-3xl border-2 border-[#2f5a45]/30 bg-white p-7 shadow-sm sm:p-9">
          <p className="text-2xl leading-relaxed text-[#1f2420] sm:text-3xl">
            {data.display_message}
          </p>

          <TactilePress className="relative mt-7">
            <VoicePulseRing active={playing} color="#2f5a45" />
            <button
              type="button"
              onClick={handleListen}
              aria-pressed={playing}
              className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl bg-[#2f5a45] px-6 py-4 text-xl font-semibold text-white transition-colors duration-150 hover:bg-[#244736]"
            >
              {playing ? (
                <>
                  <AudioBars active={playing} color="#ffffff" />
                  <Square className="h-5 w-5 fill-current" />
                </>
              ) : (
                <Volume2 className="h-7 w-7" />
              )}
              {playing ? t.stop : t.listen}
            </button>
          </TactilePress>
          {playNote && (
            <p role="status" aria-live="polite" className="mt-3 text-center text-base text-[#434c44]">
              {playNote}
            </p>
          )}
        </section>

        {/* Reply section */}
        <section className="rounded-3xl border-2 border-[#cfc6b6] bg-white p-7 shadow-sm">
          <h2 className="font-display mb-5 text-center text-3xl font-semibold">
            {t.replyTitle}
          </h2>

          <AnimatePresence mode="wait">
            {replyError && (
              <motion.div
                key="reply-err"
                role="alert"
                initial={{ opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="mb-5 rounded-2xl border-2 border-[#9f2f2f]/30 bg-[#fae8e8] p-4 text-lg font-medium text-[#9f2f2f]"
              >
                {replyError}
              </motion.div>
            )}

            {sentMessage && (
              <SuccessBloom
                key="reply-sent"
                className="mb-5 flex items-center justify-center gap-2 rounded-2xl bg-[#e6efe9] p-4 text-xl font-medium text-[#2f5a45]"
              >
                <div role="status" className="flex items-center justify-center gap-2">
                  <CheckCircle2 className="h-7 w-7 shrink-0" />
                  <span>{sentMessage}</span>
                </div>
              </SuccessBloom>
            )}
          </AnimatePresence>

          <div className="grid gap-3">
            <TactilePress>
              <button
                type="button"
                disabled={sending}
                onClick={() => sendReply('doing_well')}
                className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#2f5a45] bg-[#e6efe9] px-5 py-4 text-xl font-semibold text-[#1f3d2e] transition-colors duration-150 hover:bg-[#d8e7de] disabled:opacity-60"
              >
                <Smile className="h-7 w-7" />
                {t.doingWell}
              </button>
            </TactilePress>

            <TactilePress>
              <button
                type="button"
                disabled={sending}
                onClick={() => sendReply('call_me')}
                className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#a6522c] bg-[#f6e9e1] px-5 py-4 text-xl font-semibold text-[#7d3b1d] transition-colors duration-150 hover:bg-[#eedbd0] disabled:opacity-60"
              >
                <PhoneCall className="h-7 w-7" />
                {t.callMe}
              </button>
            </TactilePress>

            <TactilePress>
              <button
                type="button"
                disabled={sending}
                onClick={() => sendReply('thinking_of_you')}
                className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#cfc6b6] bg-[#faf7f1] px-5 py-4 text-xl font-semibold text-[#1f2420] transition-colors duration-150 hover:bg-[#f3ede2] disabled:opacity-60"
              >
                <Heart className="h-7 w-7 text-[#a6522c]" />
                {t.thinking}
              </button>
            </TactilePress>
          </div>

          <form onSubmit={handleTextReply} className="mt-6 space-y-3 border-t border-[#e2dbcf] pt-6">
            {/* Consented <=15s Voice-to-Text Reply (saaras:v4, RAM-only) */}
            <div className="space-y-1.5">
              <div className="relative">
                <VoicePulseRing active={recording} color="#a6522c" />
                <button
                  type="button"
                  disabled={transcribing}
                  aria-pressed={recording}
                  onClick={handleVoiceReply}
                  className={`flex min-h-[58px] w-full cursor-pointer items-center justify-center gap-2.5 rounded-2xl border-2 px-5 py-3 text-lg font-semibold transition-colors ${
                    recording
                      ? 'border-[#9f2f2f] bg-[#fae8e8] text-[#9f2f2f]'
                      : 'border-[#a6522c]/60 bg-[#fdf3ee] text-[#7d3b1d] hover:bg-[#f6e9e1]'
                  } disabled:opacity-60`}
                >
                  {recording ? (
                    <>
                      <AudioBars active={recording} color="#9f2f2f" />
                      <Square className="h-4 w-4 fill-current" />
                      <span>
                        {t.speakStop} ({recordSeconds}/{MAX_ELDER_VOICE_SECONDS}s)
                      </span>
                    </>
                  ) : (
                    <>
                      <Mic className="h-6 w-6" />
                      <span>{transcribing ? t.speakWorking : t.speak}</span>
                    </>
                  )}
                </button>
              </div>
              <p className="text-center text-xs text-[#535c54]">{t.speakConsent}</p>
              {voiceNote && (
                <p role="status" aria-live="polite" className="text-center text-sm text-[#7d3b1d]">
                  {voiceNote}
                </p>
              )}
            </div>

            <label htmlFor="elder-reply" className="block text-lg font-medium text-[#1f2420]">
              {t.writeLabel}
            </label>
            <textarea
              id="elder-reply"
              rows={2}
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder={t.writeHint}
              maxLength={600}
              className="w-full rounded-2xl border-2 border-[#b5ab99] bg-white p-4 text-xl text-[#1f2420] focus:border-[#2f5a45] focus:outline-none"
            />
            <TactilePress>
              <button
                type="submit"
                disabled={sending || !replyText.trim()}
                className="min-h-[60px] w-full cursor-pointer rounded-2xl bg-[#a6522c] px-6 py-3 text-xl font-semibold text-white hover:opacity-95 disabled:opacity-50"
              >
                {t.send}
              </button>
            </TactilePress>
          </form>
        </section>

        <p className="text-center text-sm text-[#535c54]">
          {t.footer(data.sender_display_name)}
        </p>
      </motion.div>
    </main>
  );
}
