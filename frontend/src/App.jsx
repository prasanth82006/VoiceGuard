import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  FileText,
  PhoneCall,
  RefreshCw,
  Search,
  Shield,
  ShieldAlert,
} from 'lucide-react';
import { api } from './api';

const SEVERITY_BADGE = {
  CRITICAL: 'bg-rose-500/20 text-rose-300 border border-rose-500/40',
  HIGH: 'bg-orange-500/20 text-orange-300 border border-orange-500/40',
  MEDIUM: 'bg-amber-500/20 text-amber-300 border border-amber-500/40',
  LOW: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40',
};

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: BarChart3 },
  { id: 'calls', label: 'Call History', icon: PhoneCall },
  { id: 'violations', label: 'Violations', icon: ShieldAlert },
  { id: 'policies', label: 'Policies', icon: Shield },
  { id: 'analytics', label: 'Analytics', icon: FileText },
  { id: 'health', label: 'System Health', icon: Activity },
];

export default function App() {
  const [page, setPage] = useState('overview');
  const [summary, setSummary] = useState(null);
  const [audits, setAudits] = useState([]);
  const [policies, setPolicies] = useState([]);
  const [health, setHealth] = useState(null);
  const [selectedCallId, setSelectedCallId] = useState(null);
  const [callDetail, setCallDetail] = useState(null);
  const [auditDetail, setAuditDetail] = useState(null);
  const [filters, setFilters] = useState({ call_id: '', agent_id: '', severity: '', policy_id: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [sumRes, audRes, polRes, hlthRes] = await Promise.all([
        api.getSummary(),
        api.getAudits(filters),
        api.getPolicies(false),
        api.getHealth(),
      ]);
      setSummary(sumRes);
      setAudits(audRes.items || []);
      setPolicies(polRes.items || []);
      setHealth(hlthRes);
    } catch (err) {
      setError(err.message || 'Failed to load VoiceGuard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const openCallDetail = async (callId) => {
    setSelectedCallId(callId);
    setPage('call-detail');
    try {
      const [callRes, audRes] = await Promise.all([
        api.getCallDetail(callId),
        api.getAuditDetail(callId),
      ]);
      setCallDetail(callRes);
      setAuditDetail(audRes);
    } catch (err) {
      setError(err.message);
    }
  };

  const applyFilters = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.getAudits(filters);
      setAudits(res.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const allViolations = audits.flatMap((a) =>
    (a.violations || []).map((v) => ({ ...v, call_id: a.call_id, agent_id: a.agent_id }))
  );

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside className="w-full md:w-64 bg-slate-900 border-b md:border-b-0 md:border-r border-slate-800 p-4 flex flex-col">
        <div className="flex items-center gap-2.5 px-2 py-3 mb-4">
          <Shield className="w-7 h-7 text-indigo-400" />
          <div>
            <h1 className="text-lg font-bold tracking-tight">VoiceGuard</h1>
            <p className="text-xs text-slate-400">AI Voice Safety & Audit</p>
          </div>
        </div>
        <nav className="flex md:flex-col gap-1 overflow-x-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = page === item.id || (page === 'call-detail' && item.id === 'calls');
            return (
              <button
                key={item.id}
                onClick={() => setPage(item.id)}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  active
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
        <div className="mt-auto pt-4 hidden md:block">
          <button
            onClick={loadAll}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Data
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-6 overflow-y-auto">
        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading && !summary ? (
          <div className="text-slate-400 text-sm py-12 text-center">Loading VoiceGuard telemetry...</div>
        ) : null}

        {page === 'overview' && summary && (
          <div className="space-y-6">
            <h2 className="text-2xl font-semibold">Compliance Overview</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <KpiCard label="Total Calls Audited" value={summary.total_audits} />
              <KpiCard label="Total Violations" value={summary.total_violations} accent="text-amber-300" />
              <KpiCard label="Critical & High Risk" value={summary.critical_and_high} accent="text-rose-400" />
              <KpiCard label="Human Review Queue" value={summary.human_review_queue} accent="text-indigo-300" />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
                <h3 className="text-sm font-semibold text-slate-300 mb-4">Violations by Category</h3>
                {Object.keys(summary.category_distribution || {}).length === 0 ? (
                  <p className="text-sm text-slate-500">No violations recorded yet.</p>
                ) : (
                  <div className="space-y-3">
                    {Object.entries(summary.category_distribution).map(([cat, count]) => (
                      <div key={cat} className="flex items-center justify-between text-sm">
                        <span className="text-slate-300 capitalize">{cat.replace(/_/g, ' ')}</span>
                        <span className="font-mono font-semibold text-indigo-300">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
                <h3 className="text-sm font-semibold text-slate-300 mb-4">Daily Call & Violation Trends</h3>
                {(summary.daily_trends || []).length === 0 ? (
                  <p className="text-sm text-slate-500">No daily trend data available.</p>
                ) : (
                  <div className="space-y-2">
                    {summary.daily_trends.map((d) => (
                      <div key={d.date} className="flex items-center justify-between text-sm border-b border-slate-800/60 pb-1.5">
                        <span className="font-mono text-slate-400">{d.date}</span>
                        <span className="text-slate-200">{d.calls} calls</span>
                        <span className="text-rose-300">{d.violations} violations</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {page === 'calls' && (
          <div className="space-y-4">
            <h2 className="text-2xl font-semibold">Call Audit History</h2>
            <form onSubmit={applyFilters} className="grid grid-cols-1 sm:grid-cols-5 gap-3 bg-slate-900 p-4 rounded-xl border border-slate-800">
              <input
                placeholder="Call ID"
                value={filters.call_id}
                onChange={(e) => setFilters({ ...filters, call_id: e.target.value })}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm"
              />
              <input
                placeholder="Agent ID"
                value={filters.agent_id}
                onChange={(e) => setFilters({ ...filters, agent_id: e.target.value })}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm"
              />
              <select
                value={filters.severity}
                onChange={(e) => setFilters({ ...filters, severity: e.target.value })}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm"
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
              <input
                placeholder="Policy ID"
                value={filters.policy_id}
                onChange={(e) => setFilters({ ...filters, policy_id: e.target.value })}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="flex items-center justify-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 rounded-lg px-4 py-1.5 text-sm font-medium"
              >
                <Search className="w-4 h-4" /> Filter
              </button>
            </form>

            <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-800/60 text-slate-400 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-3">Call ID</th>
                    <th className="px-4 py-3">Agent</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Risk Score</th>
                    <th className="px-4 py-3">Violations</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {audits.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                        No audited calls found.
                      </td>
                    </tr>
                  ) : (
                    audits.map((a) => (
                      <tr key={a.processing_key} className="hover:bg-slate-800/40">
                        <td className="px-4 py-3 font-mono text-indigo-300">{a.call_id}</td>
                        <td className="px-4 py-3">{a.agent_id}</td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${SEVERITY_BADGE[a.overall_severity]}`}>
                            {a.overall_severity}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono">{a.risk_score}</td>
                        <td className="px-4 py-3">{(a.violations || []).length}</td>
                        <td className="px-4 py-3">
                          <button
                            onClick={() => openCallDetail(a.call_id)}
                            className="text-indigo-400 hover:text-indigo-300 text-xs font-medium"
                          >
                            View Transcript →
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {page === 'call-detail' && selectedCallId && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-semibold font-mono">{selectedCallId}</h2>
              <button onClick={() => setPage('calls')} className="text-sm text-slate-400 hover:text-slate-200">
                ← Back to Call History
              </button>
            </div>
            {auditDetail?.audit && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2">
                <div className="flex flex-wrap items-center gap-3">
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${SEVERITY_BADGE[auditDetail.audit.overall_severity]}`}>
                    {auditDetail.audit.overall_severity}
                  </span>
                  <span className="text-sm text-slate-300">Risk Score: {auditDetail.audit.risk_score}/100</span>
                  <span className="text-sm text-slate-400">Duration: {auditDetail.audit.processing_duration_ms} ms</span>
                </div>
                <p className="text-sm text-slate-300">{auditDetail.audit.explanation}</p>
              </div>
            )}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
              <h3 className="text-sm font-semibold text-slate-300">Preserved Original Transcript</h3>
              {(callDetail?.transcript || []).map((turn, idx) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="text-xs font-semibold uppercase text-indigo-400 mb-1">
                    {turn.speaker} • Turn {idx}
                  </div>
                  <p className="text-sm text-slate-200">{turn.text}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {page === 'violations' && (
          <div className="space-y-4">
            <h2 className="text-2xl font-semibold">Detected Violations</h2>
            {allViolations.length === 0 ? (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center text-slate-500">
                No violations detected.
              </div>
            ) : (
              <div className="space-y-3">
                {allViolations.map((v, i) => (
                  <div key={i} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${SEVERITY_BADGE[v.severity]}`}>
                          {v.severity}
                        </span>
                        <span className="font-mono text-sm text-indigo-300">{v.policy_id} (v{v.policy_version})</span>
                      </div>
                      <span className="text-xs text-slate-400">
                        Call: {v.call_id} • Method: {v.detection_method} • Confidence: {v.confidence ?? 'N/A'}
                      </span>
                    </div>
                    <p className="text-sm text-slate-200 bg-slate-950 p-2.5 rounded border border-slate-800">
                      “{v.evidence_text}”
                    </p>
                    <p className="text-xs text-slate-400">{v.explanation}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {page === 'policies' && (
          <div className="space-y-4">
            <h2 className="text-2xl font-semibold">Active Safety Policies</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {policies.map((p) => (
                <div key={`${p.policy_id}-${p.version}`} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-sm text-indigo-300">{p.policy_id}</span>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${SEVERITY_BADGE[p.severity]}`}>
                      {p.severity} • v{p.version}
                    </span>
                  </div>
                  <h3 className="font-semibold text-slate-100">{p.name}</h3>
                  <p className="text-xs text-slate-400">{p.description}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {page === 'analytics' && summary && (
          <div className="space-y-6">
            <h2 className="text-2xl font-semibold">Analytics & Performance</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <KpiCard label="Avg Processing Latency" value={`${summary.avg_processing_ms} ms`} />
              <KpiCard label="Active Policies" value={summary.active_policies} />
              <KpiCard label="Total Calls Ingested" value={summary.total_calls} />
            </div>
          </div>
        )}

        {page === 'health' && health && (
          <div className="space-y-4">
            <h2 className="text-2xl font-semibold">System Health</h2>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
              <div className="flex items-center gap-2 text-emerald-400 font-medium">
                <CheckCircle2 className="w-5 h-5" />
                <span>API Status: {health.status}</span>
              </div>
              <p className="text-sm text-slate-300">MongoDB: {health.mongodb}</p>
              {summary && (
                <p className="text-sm text-slate-400">
                  Pending Jobs: {summary.pending_jobs} • Failed Jobs: {summary.failed_jobs}
                </p>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function KpiCard({ label, value, accent = 'text-slate-100' }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
      <p className="text-xs text-slate-400 uppercase tracking-wider">{label}</p>
      <p className={`text-3xl font-bold mt-2 ${accent}`}>{value}</p>
    </div>
  );
}
