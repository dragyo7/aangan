import { useEffect, useState, type FormEvent } from 'react';
import { useParams } from 'react-router-dom';
import { CheckCircle2, Heart, PhoneCall, Smile, Volume2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { ElderResponseType, PublicElderView, SynthesizeResponse } from '../types/api';

export function ElderViewPage() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<PublicElderView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [playing, setPlaying] = useState(false);
  const [playNote, setPlayNote] = useState<string | null>(null);
  const [replyText, setReplyText] = useState('');
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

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
          setError(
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

  const handleListen = async () => {
    if (!data || !token) return;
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
        audio.onended = () => setPlaying(false);
        audio.onerror = () => setPlaying(false);
        await audio.play();
        setPlayNote('Playing with Sarvam Bulbul voice.');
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
      setPlayNote('Reading aloud using your device voice.');
    } else {
      setPlaying(false);
      setPlayNote('Voice playback is not supported on this device.');
    }
  };

  const sendReply = async (responseType: ElderResponseType, customText?: string) => {
    if (!token) return;
    setSending(true);
    try {
      await api.post(
        `/api/v1/elder-links/public/${encodeURIComponent(token)}/reply`,
        {
          response_type: responseType,
          message: customText?.trim() || undefined,
        },
        { auth: false }
      );
      setSentMessage('Your message has been sent warmly to your family!');
      setReplyText('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send your reply.');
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
        Loading your message...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#faf7f1] p-6">
        <div className="max-w-lg rounded-3xl border-2 border-[#cfc6b6] bg-white p-8 text-center">
          <h1 className="font-display text-3xl font-semibold text-[#1f2420]">Link unavailable</h1>
          <p className="mt-4 text-xl leading-relaxed text-[#434c44]">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-[#faf7f1] px-5 py-10 text-[#1f2420]">
      <div className="w-full max-w-xl space-y-8">
        <header className="text-center">
          <p className="text-lg font-semibold uppercase tracking-wide text-[#2f5a45]">
            A message from {data.sender_display_name}
          </p>
          <h1 className="font-display mt-2 text-4xl font-semibold sm:text-5xl">
            Namaste, {data.relative_first_name}
          </h1>
        </header>

        {/* High-contrast message card */}
        <section className="rounded-3xl border-2 border-[#2f5a45]/30 bg-white p-7 shadow-sm sm:p-9">
          <p className="text-2xl leading-relaxed text-[#1f2420] sm:text-3xl">
            {data.display_message}
          </p>

          <button
            type="button"
            onClick={handleListen}
            disabled={playing}
            className="mt-7 flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl bg-[#2f5a45] px-6 py-4 text-xl font-semibold text-white transition-colors hover:bg-[#244736] disabled:opacity-70"
          >
            <Volume2 className="h-7 w-7" />
            {playing ? 'Listening...' : 'Listen to this message'}
          </button>
          {playNote && <p className="mt-3 text-center text-base text-[#434c44]">{playNote}</p>}
        </section>

        {/* Reply section */}
        <section className="rounded-3xl border-2 border-[#cfc6b6] bg-white p-7 shadow-sm">
          <h2 className="font-display mb-5 text-center text-3xl font-semibold">
            Tap to send a reply
          </h2>

          {sentMessage && (
            <div
              role="status"
              className="mb-5 flex items-center justify-center gap-2 rounded-2xl bg-[#e6efe9] p-4 text-xl font-medium text-[#2f5a45]"
            >
              <CheckCircle2 className="h-7 w-7 shrink-0" />
              <span>{sentMessage}</span>
            </div>
          )}

          <div className="grid gap-3">
            <button
              type="button"
              disabled={sending}
              onClick={() => sendReply('doing_well')}
              className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#2f5a45] bg-[#e6efe9] px-5 py-4 text-xl font-semibold text-[#1f3d2e] hover:bg-[#d8e7de]"
            >
              <Smile className="h-7 w-7" />
              I am doing well
            </button>

            <button
              type="button"
              disabled={sending}
              onClick={() => sendReply('call_me')}
              className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#a6522c] bg-[#f6e9e1] px-5 py-4 text-xl font-semibold text-[#7d3b1d] hover:bg-[#eedbd0]"
            >
              <PhoneCall className="h-7 w-7" />
              Please call me
            </button>

            <button
              type="button"
              disabled={sending}
              onClick={() => sendReply('thinking_of_you')}
              className="flex min-h-[64px] w-full cursor-pointer items-center justify-center gap-3 rounded-2xl border-2 border-[#cfc6b6] bg-[#faf7f1] px-5 py-4 text-xl font-semibold text-[#1f2420] hover:bg-[#f3ede2]"
            >
              <Heart className="h-7 w-7 text-[#a6522c]" />
              Thinking of you too
            </button>
          </div>

          <form onSubmit={handleTextReply} className="mt-6 space-y-3 border-t border-[#e2dbcf] pt-6">
            <label htmlFor="elder-reply" className="block text-lg font-medium text-[#1f2420]">
              Or write a short note
            </label>
            <textarea
              id="elder-reply"
              rows={2}
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Write here..."
              className="w-full rounded-2xl border-2 border-[#b5ab99] bg-white p-4 text-xl text-[#1f2420] focus:border-[#2f5a45] focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending || !replyText.trim()}
              className="min-h-[60px] w-full cursor-pointer rounded-2xl bg-[#a6522c] px-6 py-3 text-xl font-semibold text-white hover:opacity-95 disabled:opacity-50"
            >
              Send my note
            </button>
          </form>
        </section>

        <p className="text-center text-sm text-[#535c54]">
          This private link expires automatically and only shows this message from{' '}
          {data.sender_display_name}.
        </p>
      </div>
    </main>
  );
}
