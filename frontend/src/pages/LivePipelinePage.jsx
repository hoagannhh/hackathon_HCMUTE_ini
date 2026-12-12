import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Brain, Eye, RefreshCw, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import DualGatePipeline from '../components/DualGatePipeline'
import { TableSkeleton } from '../components/Skeletons'
import { formatTime, GATE_LABELS, statusMeta, toolLabel } from '../utils/formatters'

export default function LivePipelinePage({ latestRequest, onInspectRequest, onNotify }) {
  const [requests, setRequests] = useState([])
  const [selectedId, setSelectedId] = useState(latestRequest?.request_id || '')
  const [detail, setDetail] = useState(latestRequest || null)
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
  }, [latestRequest?.request_id])

  const handleSelect = async (id) => {
    setSelectedId(id)
    try {
      const d = await api.getRequestDetail(id)
      setDetail(d)
    } catch (err) {
      onNotify?.('danger', 'Không tải được chi tiết yêu cầu', err.message)
    }
  }

  return (
    <div className="h-full overflow-y-auto px-6 py-5">
      <div className="mx-auto max-w-6xl space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight text-[#152B2A]">
              Luồng bảo vệ Dual-Gate Trực tiếp
            </h1>
            <p className="text-xs text-[#728582]">
              Theo dõi thời gian thực từng bước kiểm duyệt từ Cổng 1 (Input Guard) đến Cổng 2 (Action Policy) và PostgreSQL
            </p>
          </div>
          <div className="flex items-center gap-2">
            {requests.length > 0 && (
              <select
                value={selectedId}
                onChange={(e) => handleSelect(e.target.value)}
                className="max-w-sm rounded-xl border border-[#D6E2DF] bg-white px-3 py-2 text-xs font-medium text-[#152B2A] focus:border-[#11594F] focus:outline-none"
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
              onClick={() => loadData(selectedId)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3 py-2 text-xs font-semibold text-[#11594F] transition hover:bg-[#F0F6F4]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Làm mới
            </button>
          </div>
        </div>

        {/* Full Animated Pipeline */}
        <DualGatePipeline request={detail} isRunning={false} />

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
                  Bộ nhớ tự học từ Nhật ký DB
                </h2>
              </div>
              <p className="mb-3 text-xs text-[#728582]">
                Rút trích tự động các mẫu bị chặn (`BLOCK`) và bị người dùng từ chối (`REJECTED`) đã che PII để Agent không lặp lại sai lầm.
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
