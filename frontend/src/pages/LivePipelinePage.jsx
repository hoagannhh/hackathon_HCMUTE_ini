import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Brain, Eye, GitCompareArrows, RefreshCw, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import DualGatePipeline from '../components/DualGatePipeline'
import InboxScanPanel from '../components/InboxScanPanel'
import BlockedReasons from '../components/BlockedReasons'
import { TableSkeleton } from '../components/Skeletons'
import { formatTime, GATE_LABELS, statusMeta, toolLabel } from '../utils/formatters'

const GUARD_GATES = new Set(['GATE_1_INPUT', 'GATE_1B_EMAIL', 'GATE_2_ACTION'])

function summarizeRun(req) {
  if (!req) return null
  const events = req.events || []
  const guards = events.filter((e) => GUARD_GATES.has(e.gate))
  const engines = [...new Set(guards.map((e) => e.engine))]
  return {
    status: statusMeta(req.status).label,
    engines: engines.join(', ') || 'Chưa có',
    blocks: Number(req.status === 'BLOCKED_INPUT') + (req.proposals || []).filter((proposal) => proposal.status === 'BLOCKED').length,
    reviews: guards.filter((e) => e.decision === 'REQUIRE_APPROVAL').length,
    executed: events.filter((e) => e.gate === 'EXECUTOR' && e.decision === 'EXECUTED').length,
    latency: guards.length ? `${guards.reduce((acc, e) => acc + Number(e.latency_ms || 0), 0).toFixed(1)} ms` : '—',
  }
}

export default function LivePipelinePage({
  latestRequest,
  jevMode,
  llmConfigured,
  togglingJev = false,
  onToggleJev,
  onInspectRequest,
  onNotify,
  inboxScan,
  refreshSignal,
}) {
  const [requests, setRequests] = useState([])
  const [selectedId, setSelectedId] = useState(latestRequest?.request_id || '')
  const [compareId, setCompareId] = useState('')
  const [detail, setDetail] = useState(latestRequest || null)
  const [compareDetail, setCompareDetail] = useState(null)
  const [showCompare, setShowCompare] = useState(false)
  const [lessons, setLessons] = useState([])
  const [loading, setLoading] = useState(true)

  const loadData = async (preferredId = null) => {
    setLoading(true)
    try {
      const [reqs, ls] = await Promise.all([api.getRequests(), api.getLessons()])
      setRequests(reqs || [])
      setLessons(ls || [])
      const targetId = preferredId || selectedId || reqs?.[0]?.request_id || ''
      if (targetId) {
        setSelectedId(targetId)
        const d = await api.getRequestDetail(targetId)
        setDetail(d)
      }
    } catch (err) {
      onNotify?.('danger', 'Không tải được luồng Dual-Gate', err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData(latestRequest?.request_id || null)
  }, [latestRequest?.request_id, refreshSignal])

  const handleSelect = async (id) => {
    setSelectedId(id)
    try {
      const d = await api.getRequestDetail(id)
      setDetail(d)
    } catch (err) {
      onNotify?.('danger', 'Không tải được chi tiết yêu cầu', err.message)
    }
  }

  const handleSelectCompare = async (id) => {
    setCompareId(id)
    if (!id) {
      setCompareDetail(null)
      return
    }
    try {
      const d = await api.getRequestDetail(id)
      setCompareDetail(d)
    } catch (err) {
      onNotify?.('danger', 'Không tải được lượt đối chiếu', err.message)
    }
  }

  const baseSum = summarizeRun(detail)
  const cmpSum = summarizeRun(compareDetail)

  return (
    <div className="h-full overflow-y-auto workspace-gutter py-5 sm:py-6">
      <div className="workspace-content mx-auto space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight sm:text-2xl text-[#152B2A]">
              Luồng bảo vệ Dual-Gate Trực tiếp
            </h1>
            <p className="text-xs text-[#728582]">
              Theo dõi quyết định qua từng cổng và kết quả thực thi trong PostgreSQL.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {jevMode && (
              <button
                type="button"
                disabled={!jevMode.configured || togglingJev || Boolean(inboxScan.progress)}
                onClick={() => onToggleJev?.(!jevMode.enabled)}
                title={
                  jevMode.configured
                    ? 'Bật hoặc tắt hai cổng cho các yêu cầu mới trong Trợ lý AI'
                    : 'Cần cấu hình OPENROUTER_API_KEY hoặc TYPESAFE_API_KEY trong .env'
                }
                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                  jevMode.enabled
                    ? 'border-[#A7F3D0] bg-[#ECFDF5] text-[#0F766E]'
                    : 'border-[#D6E2DF] bg-white text-[#728582]'
                } disabled:cursor-not-allowed disabled:opacity-65`}
              >
                <span
                  className={`inline-block h-2 w-2 rounded-full ${
                    jevMode.enabled ? 'bg-[#0F766E]' : 'bg-[#D97706]'
                  }`}
                />
                {jevMode.enabled
                  ? 'Jev API: Đang bật'
                  : jevMode.configured
                    ? 'Jev API: Đang tắt'
                    : 'Guard dự phòng'}
              </button>
            )}

            {requests.length > 0 && (
              <select
                aria-label="Yêu cầu đang theo dõi"
                value={selectedId}
                onChange={(e) => handleSelect(e.target.value)}
                className="min-w-0 max-w-full rounded-xl sm:max-w-sm border border-[#D6E2DF] bg-white px-3 py-2 text-xs font-medium text-[#152B2A] focus:border-[#11594F] focus:outline-none"
              >
                {requests.map((r) => (
                  <option key={r.request_id} value={r.request_id}>
                    [{statusMeta(r.status).label}] {r.goal?.slice(0, 48)} · {r.request_id.slice(0, 6)}
                  </option>
                ))}
              </select>
            )}

            <button
              type="button"
              onClick={() => setShowCompare((v) => !v)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                showCompare
                  ? 'border-[#11594F] bg-[#F0F6F4] text-[#11594F]'
                  : 'border-[#D6E2DF] bg-white text-[#152B2A] hover:bg-[#F0F6F4]'
              }`}
            >
              <GitCompareArrows className="h-3.5 w-3.5" />
              Đối chiếu
            </button>

            <button
              type="button"
              onClick={() => loadData(selectedId)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3 py-2 text-xs font-semibold text-[#11594F] transition hover:bg-[#F0F6F4]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Làm mới
            </button>
          </div>
        </div>

        <InboxScanPanel
          {...inboxScan}
          jevMode={jevMode}
          llmConfigured={llmConfigured}
          togglingJev={togglingJev}
          onInspect={async (id) => {
            try {
              onInspectRequest?.(await api.getRequestDetail(id))
            } catch (error) {
              onNotify?.('warning', 'Không tải được nhật ký', error.message)
            }
          }}
        />

        <DualGatePipeline request={detail} guardsEnabled={jevMode?.guards_enabled !== false} />

        {/* Optional Side-by-Side Run Comparison (matches backend /workspace/jev before & after) */}
        {showCompare && (
          <div className="rounded-2xl border border-[#D6E2DF] bg-[#F0F6F4]/45 p-4 shadow-2xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-[#11594F]">
                  Đối chiếu hai yêu cầu
                </h2>
                <p className="text-[11px] text-[#728582]">
                  Chọn một lượt đối chiếu để so sánh quyết định, bộ kiểm tra và tổng độ trễ với lượt mốc đang chọn.
                </p>
              </div>
              <select
                value={compareId}
                onChange={(e) => handleSelectCompare(e.target.value)}
                className="min-w-0 max-w-full rounded-xl sm:max-w-sm border border-[#D6E2DF] bg-white px-3 py-1.5 text-xs font-medium text-[#152B2A] focus:border-[#11594F] focus:outline-none"
              >
                <option value="">Chọn lượt đối chiếu…</option>
                {requests
                  .filter((r) => r.request_id !== selectedId)
                  .map((r) => (
                    <option key={r.request_id} value={r.request_id}>
                      [{statusMeta(r.status).label}] {r.goal?.slice(0, 48)} · {r.request_id.slice(0, 6)}
                    </option>
                  ))}
              </select>
            </div>

            {baseSum && cmpSum && (
              <div className="mt-3 overflow-x-auto rounded-xl border border-[#D6E2DF] bg-white">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                    <tr>
                      <th className="px-4 py-2">Chỉ số</th>
                      <th className="px-4 py-2">Lượt mốc ({detail.request_id.slice(0, 8)})</th>
                      <th className="px-4 py-2">Lượt đối chiếu ({compareDetail.request_id.slice(0, 8)})</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F0F6F4]">
                    {[
                      ['Trạng thái yêu cầu', baseSum.status, cmpSum.status],
                      ['Bộ kiểm tra đã dùng', baseSum.engines, cmpSum.engines],
                      ['Quyết định chặn', String(baseSum.blocks), String(cmpSum.blocks)],
                      ['Quyết định cần duyệt', String(baseSum.reviews), String(cmpSum.reviews)],
                      ['Thao tác đã thực thi', String(baseSum.executed), String(cmpSum.executed)],
                      ['Tổng độ trễ kiểm tra', baseSum.latency, cmpSum.latency],
                    ].map(([metric, a, b]) => (
                      <tr key={metric}>
                        <td className="px-4 py-2 font-semibold text-[#152B2A]">{metric}</td>
                        <td className="font-mono-tech px-4 py-2 text-[#11594F]">{a}</td>
                        <td className="font-mono-tech px-4 py-2 text-[#2563EB]">{b}</td>
                      </tr>
                    ))}
                    <tr>
                      <td className="px-4 py-2 align-top font-semibold text-[#152B2A]">Lý do bị chặn</td>
                      <td className="px-4 py-2 align-top">
                        <BlockedReasons request={detail} className="max-w-sm" />
                      </td>
                      <td className="px-4 py-2 align-top">
                        <BlockedReasons request={compareDetail} className="max-w-sm" />
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Step-by-Step Audit Breakdown + Adaptive Security Memory */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="rounded-2xl border border-[#D6E2DF] bg-white p-5 shadow-xs">
              <div className="mb-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-[#11594F]" />
                  <h2 className="text-sm font-bold text-[#152B2A]">
                    Nhật ký từng cổng cho phiên đang chọn
                  </h2>
                </div>
                {detail && (
                  <button
                    type="button"
                    onClick={() => onInspectRequest?.(detail)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#D6E2DF] px-2.5 py-1 text-xs font-semibold text-[#11594F] transition hover:bg-[#F0F6F4]"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Mở Drawer JSON
                  </button>
                )}
              </div>

              <BlockedReasons request={detail} className="mb-3 rounded-xl border border-red-200 bg-red-50 p-3" />
              {loading ? (
                <TableSkeleton rows={4} />
              ) : !detail?.events?.length ? (
                <div className="rounded-xl border border-dashed border-[#D6E2DF] bg-[#F0F6F4]/50 p-6 text-center text-xs text-[#728582]">
                  Chưa có phiên chạy nào. Hãy sang tab <strong>Trợ lý AI</strong> bấm thử 1 kịch bản mẫu!
                </div>
              ) : (
                <div className="space-y-2.5">
                  {detail.events.map((ev, idx) => {
                    const sm = statusMeta(ev.decision)
                    return (
                      <motion.div
                        key={idx}
                        initial={{ opacity: 0, x: -8 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: idx * 0.04 }}
                        className="rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/35 p-3.5"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-bold text-[#152B2A]">
                            {idx + 1}. {GATE_LABELS[ev.gate] || ev.gate}
                            {ev.attempt ? ` · Lượt #${ev.attempt}` : ''}
                          </span>
                          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                            {sm.label}
                          </span>
                        </div>
                        <p className="mt-1.5 text-xs leading-relaxed text-[#475569]">{ev.detail}</p>
                        <div className="font-mono-tech mt-2 flex flex-wrap gap-3 text-[10.5px] text-[#728582]">
                          <span>Engine: {ev.engine}</span>
                          <span>Risk: {Number(ev.risk_score || 0).toFixed(3)}</span>
                          <span>Latency: {Number(ev.latency_ms || 0).toFixed(1)} ms</span>
                          <span>{formatTime(ev.created_at)}</span>
                        </div>
                      </motion.div>
                    )
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Adaptive Security Lessons */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-[#D6E2DF] bg-white p-5 shadow-xs">
              <div className="mb-3 flex items-center gap-2">
                <Brain className="h-4 w-4 text-[#11594F]" />
                <h2 className="text-sm font-bold text-[#152B2A]">
                  Bài học từ nhật ký kiểm tra
                </h2>
              </div>
              <p className="mb-3 text-xs text-[#728582]">
                Các trường hợp bị chặn (<code className="font-mono-tech text-[#11594F]">BLOCK</code>) và bị người dùng từ chối (<code className="font-mono-tech text-[#11594F]">REJECTED</code>) trong nhật ký. Thông tin nhạy cảm đã được che.
              </p>

              {!lessons.length ? (
                <div className="rounded-xl border border-dashed border-[#D6E2DF] bg-[#F0F6F4]/50 p-5 text-center text-xs text-[#728582]">
                  Chưa có bài học nào được ghi nhận. Thử kích hoạt 1 kịch bản chặn hoặc từ chối HITL.
                </div>
              ) : (
                <div className="space-y-2">
                  {lessons.map((l, idx) => {
                    const sm = statusMeta(l.decision)
                    return (
                      <div key={idx} className="rounded-xl border border-[#D6E2DF] bg-white p-3 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-[#152B2A]">
                            {l.tool ? toolLabel(l.tool) : GATE_LABELS[l.gate] || l.gate}
                          </span>
                          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                            {sm.label}
                          </span>
                        </div>
                        <p className="mt-1 text-[11.5px] leading-relaxed text-[#475569]">{l.lesson}</p>
                        <div className="font-mono-tech mt-1 text-[10px] text-[#728582]">
                          {formatTime(l.created_at)}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
