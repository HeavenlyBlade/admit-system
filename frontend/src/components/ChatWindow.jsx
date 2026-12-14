/**
 * ChatWindow - Main chat interface with video background
 */
import { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { v4 as uuidv4 } from 'uuid';
import MessageBubble from './MessageBubble';
import TypingIndicator from './TypingIndicator';
import QuickReplyButtons from './QuickReplyButtons';
import HistorySidebar from './HistorySidebar';
import AdmissionsToolsModal from './AdmissionsToolsModal';
import { sendMessage, sendMessageStream } from '../api/chatApi';
import { getSession } from '../api/sessionsApi';
import { useAuth } from '../context/AuthContext';

const ChatWindow = ({ backButton }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [error, setError] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [toolsOpen, setToolsOpen] = useState(false);
  const [privacyModalOpen, setPrivacyModalOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  // Stream responses token-by-token via SSE; can be toggled off to use the
  // regular (non-streaming) /api/chat endpoint.
  const [useStreaming, setUseStreaming] = useState(true);
  // Privacy notice: shown once per browser session, dismissed on OK click
  const [showPrivacyNotice, setShowPrivacyNotice] = useState(
    () => !sessionStorage.getItem('admit_privacy_acknowledged')
  );
  const messagesEndRef = useRef(null);
  const topicTriggeredRef = useRef(false);

  const { user, token, logout } = useAuth();

  const defaultDept =
    user?.education_level === 'preschool' ||
    user?.education_level === 'elementary' ||
    user?.education_level === 'junior_high'
      ? 'IBED'
      : user?.education_level === 'senior_high'
      ? 'SHS'
      : 'HED';

  // On mount: restore/create session and auto-launch ?topic= deep links from HomePage
  useEffect(() => {
    let activeSid = localStorage.getItem('admit_session_id');
    if (!activeSid) {
      activeSid = uuidv4();
      localStorage.setItem('admit_session_id', activeSid);
    }
    setSessionId(activeSid);

    const params = new URLSearchParams(window.location.search);
    const topicParam = params.get('topic');
    if (topicParam && !topicTriggeredRef.current) {
      topicTriggeredRef.current = true;
      window.history.replaceState({}, '', window.location.pathname);
      setTimeout(() => {
        handleSendMessage(topicParam, activeSid);
      }, 150);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSendMessage = async (messageText = inputText, explicitSessionId = null) => {
    if (!messageText.trim() || isLoading) return;
    const activeSid = explicitSessionId || sessionId;

    const userMessage = {
      id: Date.now(),
      sender: 'user',
      content: messageText,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputText('');
    setError(null);
    setIsLoading(true);

    if (useStreaming) {
      // Streaming path: typing indicator stays up until the first token
      // arrives, then a bot bubble is created and grown token-by-token.
      let botId = null;
      let firstToken = true;

      try {
        await sendMessageStream(messageText, activeSid, token,
          (tokenText) => {
            if (firstToken) {
              firstToken = false;
              botId = Date.now() + 1;
              setIsLoading(false);
              setMessages((prev) => [...prev, {
                id: botId,
                sender: 'bot',
                content: tokenText,
                timestamp: new Date(),
                streaming: true,
              }]);
            } else if (botId) {
              setMessages((prev) => prev.map((m) =>
                m.id === botId ? { ...m, content: m.content + tokenText } : m
              ));
            }
          },
          (doneMeta) => {
            // Ensure a bubble exists even if no tokens arrived.
            if (!botId) {
              botId = Date.now() + 1;
              setMessages((prev) => [...prev, {
                id: botId,
                sender: 'bot',
                content: '',
                timestamp: new Date(),
              }]);
            }
            setMessages((prev) => prev.map((m) =>
              m.id === botId
                ? {
                    ...m,
                    streaming: false,
                    wasFallback: doneMeta.was_fallback,
                    matchedKbIds: doneMeta.matched_kb_ids,
                    sources: doneMeta.matched_kb_titles || [],
                    detailedSources: doneMeta.sources || [],
                    confidence: doneMeta.confidence ?? null,
                  }
                : m
            ));
            if (doneMeta.session_id && doneMeta.session_id !== sessionId) {
              setSessionId(doneMeta.session_id);
              localStorage.setItem('admit_session_id', doneMeta.session_id);
            }
          }
        );
      } catch {
        if (botId) {
          // Tokens already streamed before the failure: finalize the partial
          // bubble with an interruption note instead of duplicating the reply.
          setMessages((prev) => prev.map((m) =>
            m.id === botId
              ? { ...m, streaming: false, content: m.content + '\n\n⚠️ Response interrupted. Please try again.' }
              : m
          ));
        } else {
          // Nothing streamed yet: fall back to the non-streaming endpoint.
          await sendViaRegularEndpoint(messageText, activeSid);
        }
      } finally {
        setIsLoading(false);
      }
      return;
    }

    // Non-streaming path
    await sendViaRegularEndpoint(messageText, activeSid);
  };

  // Helper: send a message through the non-streaming /api/chat endpoint and
  // append the bot response (also used as a streaming failure fallback).
  const sendViaRegularEndpoint = async (messageText, explicitSessionId = null) => {
    try {
      const activeSid = explicitSessionId || sessionId;
      const response = await sendMessage(messageText, activeSid, token);
      if (response.session_id && response.session_id !== sessionId) {
        setSessionId(response.session_id);
        localStorage.setItem('admit_session_id', response.session_id);
      }
      const botMessage = {
        id: Date.now() + 1,
        sender: 'bot',
        content: response.response,
        timestamp: new Date(),
        wasFallback: response.was_fallback,
        matchedKbIds: response.matched_kb_ids,
        sources: response.matched_kb_titles || [],
        detailedSources: response.sources || [],
        confidence: response.confidence ?? null,
      };
      setMessages((prev) => [...prev, botMessage]);
    } catch (err) {
      setError(err.message);
      setMessages((prev) => [...prev, {
        id: Date.now() + 1,
        sender: 'bot',
        content: '⚠️ ' + err.message,
        timestamp: new Date(),
        isError: true,
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDismissPrivacy = () => {
    sessionStorage.setItem('admit_privacy_acknowledged', '1');
    setShowPrivacyNotice(false);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleVoiceInput = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    if (isListening) return;
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-PH';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    setIsListening(true);
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || '';
      if (transcript) {
        setInputText((prev) => (prev ? `${prev} ${transcript}` : transcript).slice(0, 500));
      }
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
    recognition.start();
  };

  async function handleSessionSelect(session) {
    try {
      const data = await getSession(session.session_id, token);
      const mapped = data.messages.map((m) => ({
        id: m.id,
        sender: m.sender,
        content: m.content,
        timestamp: m.timestamp,
        wasFallback: m.was_fallback,
      }));
      setMessages(mapped);
      setSessionId(session.session_id);
      localStorage.setItem('admit_session_id', session.session_id);
      setSidebarOpen(false);
    } catch (err) {
      console.error('Failed to load session:', err);
    }
  }

  const handleNewChat = () => {
    const newId = uuidv4();
    localStorage.setItem('admit_session_id', newId);
    setSessionId(newId);
    setMessages([]);
    setSidebarOpen(false);
  };

  return (
    <>
      <div className="relative flex flex-col h-screen overflow-hidden">

        {/* Background Video */}
        {/* TODO: compress bg-video.mp4 to <2MB using ffmpeg before production deployment */}
        {/* Hidden on mobile to avoid downloading 12MB on limited-data connections */}
        <video
          autoPlay loop muted playsInline
          preload="none"
          poster=""
          className="absolute inset-0 w-full h-full object-cover z-0 hidden md:block"
        >
          <source src="/bg-video.mp4" type="video/mp4" />
        </video>
        {/* Static fallback shown on mobile instead of the video */}
        <div className="absolute inset-0 w-full h-full z-0 bg-gradient-to-br from-blue-950 via-slate-900 to-yellow-950 md:hidden" />

        {/* Dark overlay */}
        <div className="absolute inset-0 bg-black/60 z-10" />

        {/* Privacy notice banner — RA 10173 compliance */}
        {showPrivacyNotice && (
          <div className="relative z-30 flex items-center justify-between gap-3 bg-yellow-900/80 backdrop-blur-sm border-b border-yellow-400/30 px-4 py-2 text-sm text-yellow-100">
            <span>
              Your conversation may be stored to improve this service.{' '}
              <button
                type="button"
                onClick={() => setPrivacyModalOpen(true)}
                className="underline hover:text-yellow-300 focus:outline-none focus:ring-1 focus:ring-yellow-300 rounded"
              >
                See our Privacy Policy
              </button>
              .
            </span>
            <button
              onClick={handleDismissPrivacy}
              className="flex-shrink-0 px-3 py-1 rounded-lg bg-yellow-500/30 hover:bg-yellow-500/50 text-yellow-100 font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-yellow-400"
              aria-label="Dismiss privacy notice"
            >
              OK
            </button>
          </div>
        )}

        {/* Header */}
        <div className="relative z-20 backdrop-blur-md bg-black/30 border-b border-white/10 px-4 py-4">
          <div className="max-w-4xl mx-auto flex items-center gap-3">
            {backButton && backButton}
            <img
              src="/40THAnniv_Logo.png"
              alt="SACLI Logo"
              className="w-12 h-12 object-contain drop-shadow flex-shrink-0"
            />
            <div className="flex-1 min-w-0">
              <h1 className="text-2xl font-bold text-white tracking-wide">ADMIT</h1>
              <p className="text-yellow-300 text-xs tracking-widest uppercase">
                SACLI Admissions Assistant
              </p>
            </div>

            {/* SACLI Admissions Tools button */}
            <button
              onClick={() => setToolsOpen(true)}
              className="px-3 h-8 rounded-full border border-yellow-400/40 bg-yellow-500/20 hover:bg-yellow-500/30 text-yellow-200 text-xs font-semibold flex items-center gap-1.5 transition-colors flex-shrink-0"
              aria-label="Open Admissions Tools"
              title="Enrollment Checklist, Tuition Estimator, Course Matcher & Doc Check"
            >
              <span>Tools</span>
            </button>

            {/* New Chat button — before history button */}
            <button
              onClick={handleNewChat}
              className="w-8 h-8 rounded-full border border-white/10 hover:bg-white/10 flex items-center justify-center transition-colors flex-shrink-0"
              aria-label="New chat"
              title="New chat"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4 text-white/60" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            </button>

            {/* User Info & Logout */}
            {user && (
              <div className="flex items-center gap-2">
                <div className="hidden sm:flex flex-col items-end">
                  <span className="text-white/90 text-sm font-medium">{user.username}</span>
                  <Link
                    to="/onboarding"
                    className="text-yellow-300/80 hover:text-yellow-300 text-xs capitalize transition"
                    title="Change education level"
                  >
                    {user.education_level ? `${user.education_level.replace('_', ' ')} ✎` : 'Set level ✎'}
                  </Link>
                </div>
                <button
                  onClick={() => {
                    if (confirm('Are you sure you want to logout?')) {
                      logout();
                      window.location.href = '/login';
                    }
                  }}
                  className="w-8 h-8 rounded-full border border-red-400/40 bg-red-500/20 hover:bg-red-500/30 flex items-center justify-center transition-colors flex-shrink-0"
                  aria-label="Logout"
                  title="Logout"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4 text-red-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                  </svg>
                </button>
              </div>
            )}

            {/* History button — right side of header */}
            <button
              onClick={() => setSidebarOpen(true)}
              className="w-8 h-8 rounded-full border border-white/10 hover:bg-white/10 flex items-center justify-center transition-colors flex-shrink-0"
              aria-label="Conversation history"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4 text-white/60" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </button>
          </div>
        </div>

        {/* Messages Area */}
        <div
          className="relative z-20 flex-1 overflow-y-auto px-4 py-6"
          aria-live="polite"
          aria-label="Chat messages"
        >
          <div className="max-w-4xl mx-auto space-y-4">

            {/* Welcome */}
            {messages.length === 0 && (
              <div className="text-center py-8">
                <div className="backdrop-blur-md bg-white/10 border border-white/20 rounded-2xl p-8 shadow-xl">
                  <img
                    src="/40THAnniv_Logo.png"
                    alt="SACLI Logo"
                    className="w-20 h-20 object-contain mx-auto mb-4 drop-shadow"
                  />
                  <h2 className="text-2xl font-bold text-white mb-2">
                    Welcome to ADMIT! 👋
                  </h2>
                  <p className="text-white/70 mb-2">
                    I'm here to help with your SACLI admissions and enrollment questions.
                  </p>
                  <p className="text-white/50 text-sm">
                    Choose a topic below or type your question:
                  </p>
                </div>
              </div>
            )}

            {messages.map((message, idx) => {
              const prevUserMsg =
                message.sender === 'bot' && idx > 0 && messages[idx - 1]?.sender === 'user'
                  ? messages[idx - 1].content
                  : '';
              return (
                <MessageBubble
                  key={message.id}
                  message={message}
                  user={message.sender === 'user' ? user : null}
                  sources={message.sources}
                  sessionId={sessionId}
                  userQuery={prevUserMsg}
                />
              );
            })}

            {isLoading && <TypingIndicator />}

            {/* Contextual E2E Follow-Up Chips after latest bot reply */}
            {!isLoading &&
              messages.length > 0 &&
              messages[messages.length - 1]?.sender === 'bot' &&
              !messages[messages.length - 1]?.streaming && (
                <div className="flex flex-wrap gap-2 pl-9 pt-1">
                  <button
                    type="button"
                    onClick={() => setToolsOpen(true)}
                    className="text-xs px-3 py-1.5 rounded-full bg-yellow-500/20 hover:bg-yellow-500/30 border border-yellow-400/40 text-yellow-200 font-medium transition"
                  >
                    Open Checklist &amp; Tuition Tools
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSendMessage(`What are the ${defaultDept} enrollment steps?`)}
                    className="text-xs px-3 py-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/15 text-white/80 transition"
                  >
                    Enrollment steps
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSendMessage(`What scholarships are available for ${defaultDept}?`)}
                    className="text-xs px-3 py-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/15 text-white/80 transition"
                  >
                    Scholarships
                  </button>
                  <a
                    href="https://sacli.edu.ph/admissions/"
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs px-3 py-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/15 text-white/80 transition"
                  >
                    Apply at SACLI Portal ↗
                  </a>
                </div>
              )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Quick Replies */}
        {messages.length === 0 && (
          <div className="relative z-20 px-4 pb-2">
            <div className="max-w-4xl mx-auto">
              <QuickReplyButtons onSelect={handleSendMessage} />
            </div>
          </div>
        )}

        {/* Input Area */}
        <div className="relative z-20 backdrop-blur-md bg-black/30 border-t border-white/10 px-4 py-4">
          <div className="max-w-4xl mx-auto">
            {error && (
              <div className="mb-2 text-sm text-red-300 bg-red-500/20 border border-red-400/30 px-3 py-2 rounded-lg">
                {error}
              </div>
            )}
            <div className="flex gap-3">
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Type your question here..."
                disabled={isLoading}
                maxLength={500}
                className="flex-1 px-4 py-3 rounded-xl bg-white/10 border border-white/20 text-white placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-yellow-400/60 disabled:opacity-50 transition"
              />
              {(typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)) && (
                <button
                  type="button"
                  onClick={handleVoiceInput}
                  disabled={isLoading}
                  className={`px-3 py-3 rounded-xl border transition-all flex-shrink-0 ${
                    isListening
                      ? 'bg-red-500/30 border-red-400 text-red-200 animate-pulse'
                      : 'bg-white/10 border-white/20 text-white/70 hover:text-white hover:bg-white/20'
                  }`}
                  title={isListening ? 'Listening...' : 'Speak your question'}
                  aria-label="Voice input"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 1a3 3 0 00-3 3v8a3 3 0 006 0V4a3 3 0 00-3-3z" />
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 01-14 0v-2M12 19v4M8 23h8" />
                  </svg>
                </button>
              )}
              <button
                onClick={() => handleSendMessage()}
                disabled={isLoading || !inputText.trim()}
                className="px-6 py-3 rounded-xl font-semibold text-white bg-gradient-to-r from-yellow-500 to-yellow-400 hover:from-yellow-400 hover:to-yellow-300 shadow-lg transition-all disabled:opacity-40 disabled:cursor-not-allowed"
              >
                {isLoading ? '...' : 'Send'}
              </button>
            </div>
            <div className="flex items-center justify-between mt-1">
              {/* Streaming toggle */}
              <button
                type="button"
                onClick={() => setUseStreaming((v) => !v)}
                className={`text-xs px-2 py-0.5 rounded-full border transition-colors ${
                  useStreaming
                    ? 'bg-yellow-500/20 text-yellow-300 border-yellow-400/40'
                    : 'text-white/40 border-white/10 hover:text-white/60'
                }`}
                aria-pressed={useStreaming}
                title="Toggle streaming responses (word-by-word typing)"
              >
                ⚡ Streaming {useStreaming ? 'on' : 'off'}
              </button>
              <div className="text-xs text-white/30 text-right">
                {inputText.length}/500
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* History Sidebar — rendered outside the overflow container */}
      <HistorySidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onSessionSelect={handleSessionSelect}
        currentSessionId={sessionId}
        onNewChat={handleNewChat}
      />

      {/* SACLI Admissions Copilot Tools Modal */}
      <AdmissionsToolsModal
        isOpen={toolsOpen}
        onClose={() => setToolsOpen(false)}
        onAskAdmit={(q) => handleSendMessage(q)}
        defaultLevel={defaultDept}
      />

      {/* R.A. 10173 Privacy Policy Modal */}
      {privacyModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-2xl bg-slate-900 border border-white/20 text-white p-6 shadow-2xl space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-yellow-300">Data Privacy Notice (R.A. 10173)</h3>
              <button
                onClick={() => setPrivacyModalOpen(false)}
                className="text-white/60 hover:text-white text-sm"
                aria-label="Close privacy policy"
              >
                ✕
              </button>
            </div>
            <p className="text-xs text-white/80 leading-relaxed">
              In compliance with the Data Privacy Act of 2012 (R.A. 10173), ADMIT stores anonymized
              admissions inquiries to improve response accuracy and identify missing SACLI knowledge base topics.
            </p>
            <p className="text-xs text-white/70 leading-relaxed">
              Phone numbers, email addresses, and 12-digit LRNs typed in chat are automatically redacted before logging,
              and document pre-checks run locally in your browser without uploading files.
            </p>
            <button
              onClick={() => setPrivacyModalOpen(false)}
              className="w-full py-2 rounded-xl bg-yellow-400 text-slate-950 font-semibold text-sm hover:bg-yellow-300 transition"
            >
              Got it
            </button>
          </div>
        </div>
      )}
    </>
  );
};

export default ChatWindow;
