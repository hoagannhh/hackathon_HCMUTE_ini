import { AnimatePresence, motion } from 'framer-motion'
import { Clock, Code2, Layers, Shield, X } from 'lucide-react'
import { AGENT_ROLE_CONFIG, formatTime, GATE_LABELS, statusMeta, toolLabel } from '../utils/formatters'

const agentLabel = (role) => AGENT_ROLE_CONFIG.find((item) => item.id === role)?.name
import HitlApprovalCard from './HitlApprovalCard'
import BlockedReasons from './BlockedReasons'

export default function RequestDrawer({ request, onClose, onDecision }) {
  const proposal = request?.proposals?.at(-1)
  return (
    <AnimatePresence>
      {request && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-[#152B2A]/25 backdrop-blur-[2px]"
          />
          <motion.aside
            role="dialog"
            aria-modal="true"
            aria-labelledby="request-detail-title"
            initial={{ x: '100%' }}
            animate={{ x: 0 }}
            exit={{ x: '100%' }}
            transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
            className="fixed right-0 top-0 z-50 flex h-dvh w-full max-w-xl flex-col border-l border-[#D6E2DF] bg-white shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-[#D6E2DF] px-5 py-4">
              <div>
                <div className="flex items-center gap-2">
                  <Shield className="h-4 w-4 text-[#11594F]" />
                  <h2 id="request-detail-title" className="text-sm font-bold text-[#152B2A]">
                    Chi tiết kỹ thuật & Nhật ký Audit
                  </h2>
                </div>
                <div className="font-mono-tech mt-0.5 text-[11px] text-[#728582]">
                  {request.request_id}
                </div>
              </div>
              <button
                onClick={onClose}
                aria-label="Đóng chi tiết yêu cầu"
                className="rounded-lg p-1.5 text-[#728582] transition hover:bg-[#F0F6F4] hover:text-[#152B2A]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex-1 space-y-5 overflow-y-auto p-5">
              {/* Goal & Status */}
              <div className="rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/60 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#728582]">
                    Mục tiêu gốc (đã che PII)
                  </span>
                  {(() => {
                    const sm = statusMeta(request.status)
                    return (
                      <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                        <span className={`h-1.5 w-1.5 rounded-full ${sm.dot}`} />
                        {sm.label}
                      </span>
                    )
                  })()}
                </div>
                <p className="mt-2 text-sm font-medium text-[#152B2A]">
                  {request.goal || '(Nội dung đã bị chặn tại Cổng 1)'}
                </p>
                <div className="mt-2.5 flex flex-wrap gap-2 text-[11px] text-[#728582]">
                  <span className="rounded-md bg-white px-2 py-0.5 ring-1 ring-[#D6E2DF]">
                    Role: <strong className="text-[#152B2A]">{request.agent_role}</strong>
                  </span>
                  <span className="rounded-md bg-white px-2 py-0.5 ring-1 ring-[#D6E2DF]">
                    Tool: <strong className="text-[#152B2A]">{toolLabel(request.tool_name)}</strong>
                  </span>
                  {request.email_id && (
                    <span className="rounded-md bg-white px-2 py-0.5 ring-1 ring-[#D6E2DF]">
                      Email: <strong className="font-mono-tech text-[#152B2A]">#{request.email_id}</strong>
                    </span>
                  )}
                  {request.document_id && (
                    <span className="rounded-md bg-white px-2 py-0.5 ring-1 ring-[#D6E2DF]">
                      PDF: <strong className="font-mono-tech text-[#152B2A]">#{request.document_id}</strong>
                    </span>
                  )}
                </div>
              </div>

              <BlockedReasons request={request} className="rounded-xl border border-red-200 bg-red-50 p-3" />
              {request.status === 'REVIEW' && proposal?.status === 'REVIEW' && (
                <HitlApprovalCard
                  key={`${request.request_id}/${proposal.attempt}`}
                  request={request}
                  proposal={proposal}
                  onReview={onDecision}
                  onCancel={(id) => onDecision(id, proposal.attempt, 'cancel')}
                />
              )}
              {['EXECUTED', 'FAILED'].includes(request.status) && proposal?.result?.message && (
                <p className="rounded-xl border border-[#D6E2DF] bg-white p-3 text-sm">{proposal.result.message}</p>
              )}

              {/* Multi-step Tool History (Read/Analytics calls) */}
              {request.tool_history?.length > 0 && (
                <div>
                  <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#728582]">
                    <Layers className="h-3.5 w-3.5 text-[#11594F]" />
                    Chuỗi bước công cụ (Tool History · {request.tool_history.length})
                  </h3>
                  <div className="space-y-2.5">
                    {request.tool_history.map((step, idx) => (
                      <div key={step.call_id || idx} className="rounded-xl border border-[#D6E2DF] bg-white p-3.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-[#152B2A]">
                            Bước #{idx + 1} · {toolLabel(step.tool)}
                          </span>
                          <span className="font-mono-tech rounded bg-[#F0F6F4] px-2 py-0.5 text-[10px] font-semibold text-[#11594F]">
                            {agentLabel(step.agent) || step.tool}
                          </span>
                        </div>
                        <pre className="font-mono-tech mt-2 overflow-x-auto rounded-lg bg-[#F0F6F4] p-2.5 text-[11px] text-[#152B2A]">
                          {JSON.stringify(step.args, null, 2)}
                        </pre>
                        {step.result && (
                          <pre className="font-mono-tech mt-2 max-h-40 overflow-auto rounded-lg border border-[#D6E2DF] bg-white p-2.5 text-[11px] text-[#475569]">
                            {JSON.stringify(step.result, null, 2)}
                          </pre>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Proposals Attempt 1..3 */}
              <div>
                <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#728582]">
                  <Code2 className="h-3.5 w-3.5 text-[#11594F]" />
                  Các lượt đề xuất ({request.proposals?.length || 0}/3)
                </h3>
                {!request.proposals?.length ? (
                  <div className="rounded-xl border border-dashed border-[#D6E2DF] p-3 text-xs text-[#728582]">
                    Không có đề xuất ghi/rủi ro nào lưu trong agent_proposals.
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    {request.proposals.map((p) => {
                      const sm = statusMeta(p.status)
                      return (
                        <div key={p.attempt} className="rounded-xl border border-[#D6E2DF] bg-white p-3.5">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-[#152B2A]">
                              Lượt #{p.attempt} · {toolLabel(p.tool_name)}{p.agent && agentLabel(p.agent) ? ` · ${agentLabel(p.agent)}` : ''}
                            </span>
                            <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                              {sm.label}
                            </span>
                          </div>
                          <pre className="font-mono-tech mt-2 overflow-x-auto rounded-lg bg-[#F0F6F4] p-2.5 text-[11px] text-[#152B2A]">
                            {JSON.stringify(p.tool_args, null, 2)}
                          </pre>
                          {p.result && (
                            <pre className="font-mono-tech mt-2 max-h-40 overflow-auto rounded-lg border border-[#D6E2DF] bg-white p-2.5 text-[11px] text-[#475569]">
                              {JSON.stringify(p.result, null, 2)}
                            </pre>
                          )}
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>

              {/* Audit Timeline */}
              <div>
                <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#728582]">
                  <Clock className="h-3.5 w-3.5 text-[#11594F]" />
                  Nhật ký kiểm toán (Audit Trail · {request.events?.length || 0})
                </h3>
                <div className="space-y-2">
                  {(request.events || []).map((ev, idx) => {
                    const sm = statusMeta(ev.decision)
                    return (
                      <div key={idx} className="rounded-xl border border-[#D6E2DF] bg-white p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-bold text-[#152B2A]">
                            {GATE_LABELS[ev.gate] || ev.gate}
                            {ev.attempt ? ` · #${ev.attempt}` : ''}
                          </span>
                          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                            {sm.label}
                          </span>
                        </div>
                        <p className="mt-1.5 text-xs text-[#475569]">{ev.detail}</p>
                        <div className="font-mono-tech mt-2 flex flex-wrap gap-3 text-[10.5px] text-[#728582]">
                          <span>engine: {ev.engine}</span>
                          <span>risk: {Number(ev.risk_score || 0).toFixed(3)}</span>
                          <span>latency: {Number(ev.latency_ms || 0).toFixed(1)}ms</span>
                          <span>{formatTime(ev.created_at)}</span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}
