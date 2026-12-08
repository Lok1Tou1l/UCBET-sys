import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Download, LoaderCircle, MessageCircle, Send, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useI18n } from '@/i18n';
import { getErrorMessage, http } from '@/services/http';

type Message = { role: 'user' | 'assistant'; content: string };
type ChatResponse = { reply: string };

export function ChatAssistant() {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open) endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [busy, messages, open]);

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = input.trim();
    if (!content || busy) return;

    const nextMessages = [...messages, { role: 'user' as const, content }];
    setMessages(nextMessages);
    setInput('');
    setBusy(true);
    setError('');

    try {
      const { data } = await http.post<ChatResponse>('/assistant/chat', {
        messages: nextMessages.slice(-12),
      }, { timeout: 30_000 });
      setMessages([...nextMessages, { role: 'assistant', content: data.reply }]);
    } catch (cause) {
      setError(getErrorMessage(cause, t('chat.requestError')));
    } finally {
      setBusy(false);
    }
  }

  async function downloadContext() {
    setError('');
    try {
      const { data } = await http.get<Record<string, unknown>>('/assistant/context');
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      );
      const link = document.createElement('a');
      link.href = url;
      link.download = 'ucbet-website-structure.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch (cause) {
      setError(getErrorMessage(cause, t('chat.downloadError')));
    }
  }

  return (
    <>
      {open && (
        <section
          aria-label={t('chat.title')}
          className="fixed bottom-20 end-4 z-[60] flex h-[min(640px,calc(100dvh-7rem))] w-[min(420px,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        >
          <header className="flex items-start gap-3 bg-navy-900 px-4 py-3 text-white">
            <span className="mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/10">
              <MessageCircle className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1">
              <h2 className="text-sm font-bold">{t('chat.title')}</h2>
              <p className="mt-0.5 text-xs text-white/70">{t('chat.subtitle')}</p>
            </div>
            <button
              type="button"
              onClick={downloadContext}
              aria-label={t('chat.downloadContext')}
              title={t('chat.downloadContext')}
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-white/80 hover:bg-white/10 hover:text-white"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label={t('chat.close')}
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-white/80 hover:bg-white/10 hover:text-white"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </header>

          <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
            <p className="max-w-[88%] rounded-2xl rounded-es-md bg-slate-100 px-3.5 py-2.5 text-sm text-slate-700">
              {t('chat.greeting')}
            </p>
            {messages.map((message, index) => (
              message.role === 'assistant' ? (
                <div
                  key={`${index}-${message.role}`}
                  className="max-w-[88%] break-words rounded-2xl rounded-es-md bg-slate-100 px-3.5 py-2.5 text-sm text-slate-700 [&_a]:text-brand-700 [&_a]:underline [&_code]:rounded [&_code]:bg-slate-200 [&_code]:px-1 [&_code]:py-0.5 [&_ol]:my-2 [&_ol]:list-decimal [&_ol]:ps-5 [&_p+p]:mt-2 [&_pre]:my-2 [&_pre]:overflow-x-auto [&_pre]:rounded-lg [&_pre]:bg-slate-900 [&_pre]:p-3 [&_pre]:text-xs [&_pre]:text-slate-100 [&_pre_code]:bg-transparent [&_pre_code]:p-0 [&_ul]:my-2 [&_ul]:list-disc [&_ul]:ps-5"
                >
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
                </div>
              ) : (
                <p
                  key={`${index}-${message.role}`}
                  className="ms-auto max-w-[88%] whitespace-pre-wrap rounded-2xl rounded-ee-md bg-brand-600 px-3.5 py-2.5 text-sm text-white"
                >
                  {message.content}
                </p>
              )
            ))}
            {busy && (
              <p className="flex items-center gap-2 text-sm text-slate-500">
                <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
                {t('chat.thinking')}
              </p>
            )}
            {error && (
              <p role="alert" className="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">
                {error}
              </p>
            )}
            <div ref={endRef} />
          </div>

          <p className="border-t border-slate-100 px-4 pt-2 text-[11px] leading-4 text-slate-500">
            {t('chat.disclaimer')}
          </p>
          <form onSubmit={sendMessage} className="flex items-end gap-2 p-3">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              maxLength={2000}
              rows={2}
              aria-label={t('chat.placeholder')}
              placeholder={t('chat.placeholder')}
              className="min-h-11 flex-1 resize-none rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-800 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              aria-label={t('chat.send')}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
            </button>
          </form>
        </section>
      )}
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-label={open ? t('chat.close') : t('chat.open')}
        aria-expanded={open}
        className="fixed bottom-4 end-4 z-[60] flex h-14 w-14 items-center justify-center rounded-full bg-brand-600 text-white shadow-xl transition hover:scale-105 hover:bg-brand-700 focus-visible:ring-4 focus-visible:ring-brand-500/30"
      >
        {open ? <X className="h-6 w-6" /> : <MessageCircle className="h-6 w-6" />}
      </button>
    </>
  );
}
