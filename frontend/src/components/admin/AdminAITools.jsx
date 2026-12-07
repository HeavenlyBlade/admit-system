/**
 * AdminAITools - Tier 2 Admin AI & Evaluation Panel:
 * 1. Self-Healing KB Gap Clustering + 1-Click AI Draft
 * 2. Automated RAG Evaluation Suite (LLM-as-a-Judge)
 * 3. Office Handoff Tickets Manager
 */
import { useState, useEffect } from 'react';
import {
  getKBGaps,
  draftKBFromGap,
  runRAGEvaluation,
  getTickets,
  updateTicket,
} from '../../api/adminApi';

export const AdminAIToolsPanel = ({ onDraftReady }) => {
  const [gaps, setGaps] = useState([]);
  const [gapsLoading, setGapsLoading] = useState(false);
  const [draftingId, setDraftingId] = useState(null);

  const [evalResult, setEvalResult] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [customQueries, setCustomQueries] = useState('');

  const [error, setError] = useState('');

  const loadGaps = async () => {
    setGapsLoading(true);
    setError('');
    try {
      const data = await getKBGaps();
      setGaps(data || []);
    } catch (err) {
      setError('Failed to load KB gap clusters.');
    } finally {
      setGapsLoading(false);
    }
  };

  useEffect(() => {
    loadGaps();
  }, []);

  const handleDraft = async (gap) => {
    setDraftingId(gap.cluster_id);
    setError('');
    try {
      const draft = await draftKBFromGap({
        representative_query: gap.representative_query,
        sample_queries: gap.sample_queries,
      });
      onDraftReady?.(draft);
    } catch (err) {
      setError('Failed to generate AI KB draft. Check Groq API configuration.');
    } finally {
      setDraftingId(null);
    }
  };

  const handleRunEval = async () => {
    setEvalLoading(true);
    setError('');
    try {
      const list = customQueries
        .split('\n')
        .map((q) => q.trim())
        .filter(Boolean);
      const res = await runRAGEvaluation(list.length > 0 ? list : null);
      setEvalResult(res);
    } catch (err) {
      setError('RAG evaluation failed. Ensure backend & Groq API are reachable.');
    } finally {
      setEvalLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Section 1: Self-Healing KB Gap Clustering */}
      <div className="bg-white rounded-xl shadow p-6">
        <div className="flex flex-wrap justify-between items-center gap-3 mb-4">
          <div>
            <h2 className="text-xl font-bold text-gray-800">Self-Healing Knowledge Base (Gap Clusters)</h2>
            <p className="text-sm text-gray-500">
              Semantically groups unanswered fallback queries and drafts starter KB entries in one click.
            </p>
          </div>
          <button
            onClick={loadGaps}
            disabled={gapsLoading}
            className="px-4 py-2 text-sm bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg font-medium"
          >
            {gapsLoading ? 'Clustering...' : '↻ Refresh Clusters'}
          </button>
        </div>

        {gaps.length === 0 ? (
          <div className="text-sm text-gray-500 py-6 text-center bg-gray-50 rounded-lg">
            {gapsLoading ? 'Analyzing fallback logs...' : 'No recurring unanswered queries found yet.'}
          </div>
        ) : (
          <div className="space-y-3">
            {gaps.map((g) => (
              <div
                key={g.cluster_id}
                className="border border-gray-200 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-amber-100 text-amber-800">
                      {g.count}× asked
                    </span>
                    <span className="font-semibold text-gray-800 text-sm">
                      "{g.representative_query}"
                    </span>
                  </div>
                  {g.sample_queries?.length > 1 && (
                    <div className="text-xs text-gray-500 mt-1">
                      Similar: {g.sample_queries.slice(1).join(' • ')}
                    </div>
                  )}
                </div>
                <button
                  onClick={() => handleDraft(g)}
                  disabled={draftingId === g.cluster_id}
                  className="px-4 py-2 text-xs font-semibold rounded-lg bg-sacli-green text-white hover:bg-sacli-green-dark disabled:opacity-50 flex-shrink-0"
                >
                  {draftingId === g.cluster_id ? 'Drafting...' : 'Draft KB Entry'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Section 2: Automated RAG Evaluation Suite */}
      <div className="bg-white rounded-xl shadow p-6">
        <div className="flex flex-wrap justify-between items-center gap-3 mb-4">
          <div>
            <h2 className="text-xl font-bold text-gray-800">Automated RAG Evaluation (LLM-as-a-Judge)</h2>
            <p className="text-sm text-gray-500">
              Measures Faithfulness, Answer Relevance, and Context Precision for thesis Chapter IV metrics.
            </p>
          </div>
          <button
            onClick={handleRunEval}
            disabled={evalLoading}
            className="px-5 py-2.5 text-sm font-semibold rounded-lg bg-sacli-green text-white hover:bg-sacli-green-dark disabled:opacity-50"
          >
            {evalLoading ? 'Running Evaluation...' : 'Run RAG Evaluation'}
          </button>
        </div>

        <textarea
          rows={3}
          value={customQueries}
          onChange={(e) => setCustomQueries(e.target.value)}
          placeholder="Optional: enter custom test questions (one per line). Leave blank to run the 5 built-in SACLI benchmark queries."
          className="w-full p-3 text-sm border border-gray-200 rounded-lg mb-4 focus:outline-none focus:ring-2 focus:ring-sacli-green"
        />

        {evalResult && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: 'Avg Faithfulness', val: `${Math.round(evalResult.avg_faithfulness * 100)}%` },
                { label: 'Avg Relevance', val: `${Math.round(evalResult.avg_answer_relevance * 100)}%` },
                { label: 'Context Precision', val: `${Math.round(evalResult.avg_context_precision * 100)}%` },
                { label: 'Avg Similarity', val: `${Math.round(evalResult.avg_similarity * 100)}%` },
              ].map((m, i) => (
                <div key={i} className="bg-gray-50 border border-gray-200 rounded-lg p-3 text-center">
                  <div className="text-xs text-gray-500">{m.label}</div>
                  <div className="text-2xl font-bold text-sacli-green mt-1">{m.val}</div>
                </div>
              ))}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left border-collapse">
                <thead>
                  <tr className="border-b text-gray-600 bg-gray-50">
                    <th className="p-2.5">Query</th>
                    <th className="p-2.5">Sim</th>
                    <th className="p-2.5">Faithful</th>
                    <th className="p-2.5">Relevant</th>
                    <th className="p-2.5">Precision</th>
                    <th className="p-2.5">Judge Note</th>
                  </tr>
                </thead>
                <tbody>
                  {evalResult.results.map((r, i) => (
                    <tr key={i} className="border-b last:border-0">
                      <td className="p-2.5 font-medium text-gray-800 max-w-xs">{r.query}</td>
                      <td className="p-2.5">{r.top_similarity}</td>
                      <td className="p-2.5">{r.faithfulness}</td>
                      <td className="p-2.5">{r.answer_relevance}</td>
                      <td className="p-2.5">{r.context_precision}</td>
                      <td className="p-2.5 text-xs text-gray-600">{r.judge_note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export const AdminTicketsPanel = () => {
  const [tickets, setTickets] = useState([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(false);

  const loadTickets = async (status = filter) => {
    setLoading(true);
    try {
      const data = await getTickets(status || null);
      setTickets(data || []);
    } catch {
      setTickets([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTickets(filter);
  }, [filter]);

  const handleStatusChange = async (id, newStatus) => {
    try {
      await updateTicket(id, { status: newStatus });
      loadTickets(filter);
    } catch {
      // ignore
    }
  };

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <div className="flex flex-wrap justify-between items-center gap-3 mb-4">
        <div>
          <h2 className="text-xl font-bold text-gray-800">Office Handoff Inquiry Tickets</h2>
          <p className="text-sm text-gray-500">
            Unanswered inquiries escalated by applicants from fallback responses.
          </p>
        </div>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-gray-200 rounded-lg"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="in_progress">In Progress</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      {loading ? (
        <div className="text-sm text-gray-500 py-6 text-center">Loading tickets...</div>
      ) : tickets.length === 0 ? (
        <div className="text-sm text-gray-500 py-6 text-center bg-gray-50 rounded-lg">
          No inquiry tickets found.
        </div>
      ) : (
        <div className="space-y-3">
          {tickets.map((t) => (
            <div key={t.id} className="border border-gray-200 rounded-lg p-4 flex flex-col sm:flex-row justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold px-2 py-0.5 rounded bg-blue-100 text-blue-800">
                    {t.target_office}
                  </span>
                  <span className="text-xs text-gray-400">
                    {new Date(t.created_at).toLocaleString()}
                  </span>
                </div>
                <div className="text-sm font-medium text-gray-800">{t.user_query}</div>
                {(t.applicant_name || t.contact_email) && (
                  <div className="text-xs text-gray-500">
                    From: {t.applicant_name || 'Applicant'} {t.contact_email ? `(${t.contact_email})` : ''}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                <select
                  value={t.status}
                  onChange={(e) => handleStatusChange(t.id, e.target.value)}
                  className="px-2.5 py-1.5 text-xs font-semibold border border-gray-300 rounded-lg"
                >
                  <option value="open">Open</option>
                  <option value="in_progress">In Progress</option>
                  <option value="resolved">Resolved</option>
                </select>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
