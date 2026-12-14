/**
 * MessageBubble - Individual message display component
 * Accepts optional `user` prop for authenticated user avatar display.
 * Accepts optional `sources` prop (array of KB title strings) shown for bot
 * messages that were generated from retrieved knowledge base entries.
 */
import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { submitTicket } from '../api/chatApi';

const MessageBubble = ({ message, user, sources, sessionId, userQuery }) => {
  const isUser = message.sender === 'user';
  const isError = message.isError;
  const [expandedSrcIdx, setExpandedSrcIdx] = useState(null);
  const [showTicketForm, setShowTicketForm] = useState(false);
  const [ticketOffice, setTicketOffice] = useState("Registrar's Office");
  const [ticketEmail, setTicketEmail] = useState(user?.email || '');
  const [ticketStatus, setTicketStatus] = useState('idle'); // idle | sending | sent | error

  // Prefer detailedSources when available, otherwise fall back to plain string sources
  const detailedSources = !isUser && message.detailedSources?.length > 0 ? message.detailedSources : null;
  const messageSources = !isUser && sources && sources.length > 0 ? sources : [];

  const handleSpeak = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const cleanText = (message.content || '').replace(/[*#`_]/g, '');
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.lang = 'en-PH';
    window.speechSynthesis.speak(utter);
  };

  const handleTicketSubmit = async (e) => {
    e.preventDefault();
    setTicketStatus('sending');
    try {
      await submitTicket({
        session_id: sessionId || null,
        target_office: ticketOffice,
        user_query: userQuery || message.content.slice(0, 300),
        applicant_name: user?.name || null,
        contact_email: ticketEmail || null,
      });
      setTicketStatus('sent');
    } catch {
      setTicketStatus('error');
    }
  };

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} items-end gap-2 animate-fadeIn`}>
      {/* Bot side — placeholder for symmetry (no avatar needed) */}
      {!isUser && <div className="w-7 flex-shrink-0" />}

      <div
        className={`max-w-[75%] rounded-2xl px-4 py-3 shadow-lg ${
          isUser
            ? 'bg-yellow-500/80 backdrop-blur text-white rounded-br-none border border-yellow-400/30'
            : isError
            ? 'bg-red-500/20 backdrop-blur text-red-200 border border-red-400/30 rounded-bl-none'
            : 'bg-white/15 backdrop-blur text-white border border-white/20 rounded-bl-none'
        }`}
      >
        {isUser ? (
          /* User messages: plain text, no markdown needed */
          <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
            {message.content}
          </div>
        ) : (
          /* Bot messages: render markdown so **bold**, bullets, links display correctly */
          <div className="prose prose-sm prose-invert max-w-none text-sm leading-relaxed
                          prose-p:my-1 prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5
                          prose-strong:text-white prose-a:text-yellow-300 prose-a:underline
                          prose-headings:text-white prose-code:text-yellow-200
                          prose-blockquote:border-l-yellow-400 prose-blockquote:text-white/70">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        )}

        {/* Grounded Sources & Confidence — only for grounded bot responses */}
        {(detailedSources || messageSources.length > 0) && (
          <div className="mt-2 pt-2 border-t border-white/10">
            <div className="flex items-center justify-between gap-2 mb-1">
              <span className="text-xs text-white/50">Verified Sources:</span>
              {typeof message.confidence === 'number' && message.confidence > 0 && (
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-green-500/20 text-green-300 border border-green-400/30">
                  ✓ {Math.round(message.confidence * 100)}% grounded
                </span>
              )}
            </div>
            <div className="flex flex-wrap gap-1">
              {detailedSources
                ? detailedSources.map((src, index) => (
                    <button
                      key={src.id || index}
                      type="button"
                      onClick={() => setExpandedSrcIdx(expandedSrcIdx === index ? null : index)}
                      className="inline-flex items-center gap-1 text-xs bg-white/10 hover:bg-white/20 text-white/80 px-2 py-0.5 rounded-full transition"
                      title="Click to preview KB snippet"
                    >
                      <span>{src.title}</span>
                      {src.department && (
                        <span className="text-[10px] text-yellow-300 font-semibold">({src.department})</span>
                      )}
                    </button>
                  ))
                : messageSources.map((src, index) => (
                    <span
                      key={index}
                      className="inline-flex items-center gap-1 text-xs bg-white/10 text-white/70 px-2 py-0.5 rounded-full"
                    >
                      {src}
                    </span>
                  ))}
            </div>
            {detailedSources && expandedSrcIdx !== null && detailedSources[expandedSrcIdx] && (
              <div className="mt-2 p-2.5 rounded-lg bg-black/30 border border-white/10 text-xs text-white/75">
                <div className="font-semibold text-yellow-300 mb-0.5">
                  {detailedSources[expandedSrcIdx].title} • {Math.round((detailedSources[expandedSrcIdx].similarity_score || 0) * 100)}% match
                </div>
                <div>{detailedSources[expandedSrcIdx].snippet}</div>
              </div>
            )}
          </div>
        )}

        <div className={`flex items-center justify-between gap-2 text-xs mt-2 ${isUser ? 'text-white/60' : 'text-white/40'}`}>
          <span>
            {new Date(message.timestamp).toLocaleTimeString('en-US', {
              hour: '2-digit',
              minute: '2-digit',
            })}
          </span>
          {!isUser && !isError && typeof window !== 'undefined' && 'speechSynthesis' in window && (
            <button
              type="button"
              onClick={handleSpeak}
              className="text-[11px] text-white/50 hover:text-yellow-300 transition"
              title="Read response aloud"
            >
              Listen
            </button>
          )}
        </div>
        {message.wasFallback && (
          <div className="mt-2 pt-2 border-t border-white/10">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs text-white/50 italic">Redirected to office</span>
              {ticketStatus !== 'sent' && (
                <button
                  type="button"
                  onClick={() => setShowTicketForm((v) => !v)}
                  className="text-xs px-2.5 py-1 rounded-lg bg-yellow-500/20 hover:bg-yellow-500/30 border border-yellow-400/40 text-yellow-200 transition"
                >
                  Send Inquiry Ticket
                </button>
              )}
            </div>

            {ticketStatus === 'sent' && (
              <div className="mt-2 text-xs text-green-300 bg-green-500/15 border border-green-400/30 rounded-lg px-2.5 py-1.5">
                ✓ Inquiry ticket submitted to {ticketOffice}.
              </div>
            )}

            {showTicketForm && ticketStatus !== 'sent' && (
              <form onSubmit={handleTicketSubmit} className="mt-2 space-y-2 bg-black/30 p-2.5 rounded-lg border border-white/10">
                <select
                  value={ticketOffice}
                  onChange={(e) => setTicketOffice(e.target.value)}
                  className="w-full px-2 py-1 rounded bg-white/10 border border-white/20 text-xs text-white"
                >
                  <option className="bg-slate-900">Registrar&apos;s Office</option>
                  <option className="bg-slate-900">Accounting / Cashier Office</option>
                  <option className="bg-slate-900">Scholarship Office</option>
                  <option className="bg-slate-900">Admissions / CCO</option>
                </select>
                <input
                  type="email"
                  value={ticketEmail}
                  onChange={(e) => setTicketEmail(e.target.value)}
                  placeholder="Your email (optional, for reply)"
                  className="w-full px-2 py-1 rounded bg-white/10 border border-white/20 text-xs text-white placeholder-white/40"
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setShowTicketForm(false)}
                    className="text-xs text-white/50 hover:text-white px-2 py-1"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={ticketStatus === 'sending'}
                    className="text-xs px-3 py-1 rounded bg-yellow-500 text-slate-900 font-semibold hover:bg-yellow-400 disabled:opacity-50"
                  >
                    {ticketStatus === 'sending' ? 'Sending...' : 'Submit Ticket'}
                  </button>
                </div>
                {ticketStatus === 'error' && (
                  <div className="text-[11px] text-red-300">Could not submit ticket. Please try again.</div>
                )}
              </form>
            )}
          </div>
        )}
      </div>

      {/* User avatar — shown on the right of user messages */}
      {isUser && (
        <div className="flex-shrink-0">
          {user?.avatar_url ? (
            <img
              src={user.avatar_url}
              alt={user.name || 'You'}
              className="w-7 h-7 rounded-full object-cover"
            />
          ) : user ? (
            <div className="w-7 h-7 rounded-full bg-yellow-500 flex items-center justify-center text-xs font-bold text-white">
              {(user.username || user.name)?.charAt(0)?.toUpperCase() || 'U'}
            </div>
          ) : (
            /* Anonymous user — small icon placeholder */
            <div className="w-7 h-7 rounded-full bg-white/20 flex items-center justify-center">
              <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4 text-white/60" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 12c2.7 0 4.8-2.1 4.8-4.8S14.7 2.4 12 2.4 7.2 4.5 7.2 7.2 9.3 12 12 12zm0 2.4c-3.2 0-9.6 1.6-9.6 4.8v2.4h19.2v-2.4c0-3.2-6.4-4.8-9.6-4.8z"/>
              </svg>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default MessageBubble;
