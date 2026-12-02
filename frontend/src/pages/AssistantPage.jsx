import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, Send, Sparkles } from 'lucide-react';
import { apiRequest } from '../api/client';

const SAMPLE_PROMPTS = [
  'Show active IT & Cloud tenders and their deadlines',
  'Which tenders have corrigendums or amendments?',
  'Check eligibility details for TS-2026-001',
  'What is the status of my bids?',
];

export default function AssistantPage() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hello! I am the TenderSphere AI Assistant. Ask me about published tenders, deadlines, EMD requirements, corrigendums, or your bid statuses.',
      references: [],
      advisory:
        'Advisory AI output only — verify against official tender documents before any official procurement decision.',
    },
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const sendQuery = async (text) => {
    const prompt = (text || '').trim();
    if (!prompt || sending) return;

    setMessages((prev) => [...prev, { role: 'user', text: prompt }]);
    setInput('');
    setSending(true);
    try {
      const data = await apiRequest('/api/assistant/query', {
        method: 'POST',
        body: { query: prompt },
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: data.answer,
          references: data.references || [],
          advisory: data.advisory_notice,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Error: ${err.message}`, references: [] },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendQuery(input);
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-4xl flex-col space-y-4">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <Bot className="h-6 w-6 text-brand-600" /> AI Procurement Assistant
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Grounded conversational queries over authorized TenderSphere records.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {SAMPLE_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => sendQuery(p)}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:border-brand-500 hover:text-brand-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
          >
            <Sparkles className="h-3 w-3 text-brand-600" /> {p}
          </button>
        ))}
      </div>

      <div className="card flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                msg.role === 'user'
                  ? 'bg-brand-600 text-white'
                  : 'border border-slate-200 bg-slate-50 text-slate-800 dark:border-slate-800 dark:bg-slate-800/70 dark:text-slate-100'
              }`}
            >
              <p className="whitespace-pre-line">{msg.text}</p>
              {msg.references?.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {msg.references.map((ref) => (
                    <Link
                      key={`${ref.type}-${ref.id}`}
                      to={`/tenders/${ref.id}`}
                      className="rounded-md bg-brand-100 px-2 py-0.5 text-xs font-semibold text-brand-700 hover:underline dark:bg-brand-500/20 dark:text-brand-100"
                    >
                      {ref.label}: {ref.title}
                    </Link>
                  ))}
                </div>
              )}
              {msg.advisory && (
                <p className="mt-2 border-t border-slate-200/70 pt-1.5 text-[11px] italic opacity-75 dark:border-slate-700">
                  {msg.advisory}
                </p>
              )}
            </div>
          </div>
        ))}
        {sending && <div className="text-xs text-slate-500">Analyzing authorized records...</div>}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about tenders, corrigendums, eligibility, or deadlines..."
          className="input-field"
        />
        <button type="submit" disabled={sending || !input.trim()} className="btn-primary shrink-0">
          <Send className="h-4 w-4" /> Send
        </button>
      </form>
    </div>
  );
}
