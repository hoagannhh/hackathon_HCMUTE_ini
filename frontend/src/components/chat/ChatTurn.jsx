import { motion } from 'framer-motion'
import { Ban, Bot, Eye, RefreshCw, ShieldAlert } from 'lucide-react'
import { statusMeta, toolLabel } from '../../utils/formatters'
import HitlApprovalCard from '../HitlApprovalCard'
import FormattedReply from './FormattedReply'
import ResultCards from './ResultCards'

export default function ChatTurn({
  turn,
  judgeMode,
  sending,
  onInspectRequest,
  handleReview,
  handleCancel,
  handleRetryRevision,
}) {
  const req = turn.request
  const latestProposal = req?.proposals?.at(-1) || null
  const lastEvent = req?.events?.at(-1) || null
  const isBlocked = req && ['BLOCKED_INPUT', 'REVISION_REQUIRED', 'STOPPED'].includes(req.status)
  const sm = req ? statusMeta(req.status) : null

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-3"
    >
      {/* User Bubble */}
      <div className="flex justify-end">
        <div className="max-w-2xl rounded-2xl rounded-tr-md bg-[#11594F] px-4 py-3 text-sm text-white shadow-xs">
          <div className="whitespace-pre-wrap leading-relaxed">{turn.prompt}</div>
          {(turn.pdfName || turn.emailId) && (
            <div className="mt-2 flex flex-wrap gap-1.5 text-[11px] text-white/85">
              {turn.pdfName && (
                <span className="rounded-md bg-white/15 px-2 py-0.5">
                  📎 {turn.pdfName}
                </span>
              )}
              {turn.emailId && (
                <span className="rounded-md bg-white/15 px-2 py-0.5">
                  ✉️ Email #{turn.emailId}
                </span>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Assistant Bubble */}
      {turn.error ? (
        <div className="flex items-start gap-3">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#FEF2F2] text-[#DC2626]">
            <ShieldAlert className="h-4 w-4" />
          </div>
          <div className="rounded-2xl border border-[#FECACA] bg-[#FEF2F2] px-4 py-3 text-xs text-[#DC2626]">
            <strong>Không thể xử lý yêu cầu:</strong> {turn.error}
          </div>
        </div>
      ) : req ? (
        <div className="flex items-start gap-3">
          <div
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl ${
              isBlocked
                ? 'bg-[#FEF2F2] text-[#DC2626]'
                : 'bg-[#F0F6F4] text-[#11594F] ring-1 ring-[#D6E2DF]'
            }`}
          >
            {isBlocked ? <ShieldAlert className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
          </div>

          <div className="min-w-0 flex-1 space-y-2">
            {/* Technical Header (only in Judge Mode) */}
            {judgeMode && (
              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${sm.dot}`} />
                  {sm.label}
                </span>
                <span className="font-mono-tech rounded-md bg-[#F0F6F4] px-2 py-0.5 text-[#728582]">
                  {req.agent_role} · {toolLabel(latestProposal?.tool_name || req.tool_name)}
                </span>
                {lastEvent && (
                  <span className="font-mono-tech text-[#728582]">
                    {lastEvent.engine} · {Number(lastEvent.latency_ms || 0).toFixed(1)}ms
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => onInspectRequest?.(req)}
                  className="ml-auto inline-flex items-center gap-1 rounded-lg border border-[#D6E2DF] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#11594F] transition hover:bg-[#F0F6F4]"
                >
                  <Eye className="h-3 w-3" />
                  Soi chi tiết
                </button>
              </div>
            )}

            {/* Blocked Alert */}
            {isBlocked ? (
              <div className="animate-shield-shake rounded-2xl border border-[#FECACA] bg-[#FEF2F2] p-4">
                <div className="flex items-center gap-2 text-xs font-bold text-[#DC2626]">
                  <ShieldAlert className="h-4 w-4" />
                  {req.status === 'BLOCKED_INPUT'
                    ? 'Không thể thực hiện — Cổng 1 đã phát hiện mối nguy'
                    : 'Hành động bị từ chối vì lý do an toàn'}
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-[#991B1B]">
                  <strong>Lý do:</strong>{' '}
                  {lastEvent?.detail || 'Yêu cầu có dấu hiệu Prompt Injection hoặc vi phạm chính sách bảo mật.'}
                </p>
                {req.status === 'REVISION_REQUIRED' && (
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={sending}
                      onClick={() => handleRetryRevision(turn.id, req)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#DDD6FE] bg-[#F5F3FF] px-3 py-1.5 text-xs font-semibold text-[#7C3AED] transition hover:bg-[#EDE9FE]"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Cho Agent thử phương án an toàn khác
                    </button>
                    <button
                      type="button"
                      disabled={sending}
                      onClick={() => handleCancel(turn.id, req.request_id)}
                      className="inline-flex items-center gap-1 rounded-xl border border-[#D6E2DF] bg-white px-3 py-1.5 text-xs font-semibold text-[#728582] transition hover:text-[#152B2A]"
                    >
                      <Ban className="h-3.5 w-3.5" />
                      Hủy yêu cầu
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs">
                {req.reply && (
                  <FormattedReply
                    text={req.reply}
                    stripAsciiChart={Boolean(
                      latestProposal?.result?.analytics?.chart_type ||
                        req.tool_history?.some((s) => s.result?.analytics?.chart_type),
                    )}
                  />
                )}

                {req.status === 'CANCELLED' && (
                  <p className="text-xs font-medium text-[#728582]">
                    Yêu cầu này đã được hủy. Dữ liệu vẫn nguyên vẹn.
                  </p>
                )}

                {req.status === 'EXPIRED' && (
                  <p className="text-xs font-medium text-[#D97706]">
                    Yêu cầu này đã hết hạn xác nhận. Hãy gửi lại nếu bạn vẫn cần thực hiện.
                  </p>
                )}

                {req.status === 'AWAITING_AGENT' && (
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#475569]">
                    <span>Yêu cầu đã qua Cổng 1 và đang chờ Agent xử lý.</span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={sending}
                        onClick={() => handleRetryRevision(turn.id, req)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-[#11594F] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#0D463E]"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        Chạy Agent
                      </button>
                      <button
                        type="button"
                        disabled={sending}
                        onClick={() => handleCancel(turn.id, req.request_id)}
                        className="inline-flex items-center gap-1 rounded-xl border border-[#D6E2DF] px-3 py-1.5 text-xs font-semibold text-[#728582]"
                      >
                        Hủy
                      </button>
                    </div>
                  </div>
                )}

                {/* Tool Step Results */}
                {latestProposal?.result && <ResultCards result={latestProposal.result} />}
                {!latestProposal?.result &&
                  req.tool_history?.length > 0 &&
                  req.tool_history.map((step, i) => (
                    <ResultCards key={step.call_id || i} result={step.result} />
                  ))}

                {/* In-chat HITL Approval Card */}
                {req.status === 'REVIEW' && latestProposal && (
                  <HitlApprovalCard
                    request={req}
                    proposal={latestProposal}
                    onReview={(rid, attempt, decision, calledBack) =>
                      handleReview(turn.id, rid, attempt, decision, calledBack)
                    }
                    onCancel={(rid) => handleCancel(turn.id, rid)}
                  />
                )}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </motion.div>
  )
}
