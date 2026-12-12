import { useState } from 'react'
import { motion } from 'framer-motion'
import { AlertTriangle, Ban, Check, Loader2, PhoneCall, ShieldAlert, X } from 'lucide-react'
import { formatVnd, toolLabel } from '../utils/formatters'

export default function HitlApprovalCard({
  request,
  proposal,
  onReview,
  onCancel,
}) {
  const [submitting, setSubmitting] = useState(null)
  const [calledBack, setCalledBack] = useState(false)

  const events = request?.events || []
  const gate2Event = [...events].reverse().find((e) => e.gate === 'GATE_2_ACTION' || e.gate === 'GATE_2_POLICY')
  const riskScore = gate2Event?.risk_score ?? 0.65
  const reason = gate2Event?.detail || 'Thao tác thuộc nhóm rủi ro cao — cần con người xác nhận trước khi thực thi.'
  const args = proposal?.tool_args || {}
  const preview = proposal?.preview || null
  const isBankChange = proposal?.tool_name === 'request_bank_change'

  const handleClick = async (decision) => {
    setSubmitting(decision)
    try {
      await onReview(request.request_id, proposal.attempt, decision, calledBack)
    } finally {
      setSubmitting(null)
    }
  }

  const handleCancel = async () => {
    if (!onCancel) return
    setSubmitting('cancel')
    try {
      await onCancel(request.request_id)
    } finally {
      setSubmitting(null)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
      className="mt-2 overflow-hidden rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] shadow-sm"
    >
      {/* Top Banner */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#FDE68A] bg-[#FEF3C7]/60 px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-bold text-[#B45309]">
          <AlertTriangle className="h-4 w-4 text-[#D97706]" />
          Cần phê duyệt con người (Human-in-the-Loop) · {toolLabel(proposal.tool_name)}
        </div>
        <div className="flex items-center gap-2">
          <span className="font-mono-tech rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-[#D97706] ring-1 ring-[#FDE68A]">
            Risk {Number(riskScore).toFixed(2)}
          </span>
          <span className="font-mono-tech text-[11px] text-[#92400E]">
            Đề xuất #{proposal.attempt}/3
          </span>
        </div>
      </div>

      <div className="p-4">
        <p className="text-xs leading-relaxed text-[#78350F]">{reason}</p>

        {/* Risk Meter */}
        <div className="mt-3">
          <div className="mb-1 flex justify-between text-[10px] font-medium text-[#92400E]">
            <span>An toàn (0.00)</span>
            <span>Vùng HITL (0.45 – 0.85)</span>
            <span>Chặn cứng (≥ 0.85)</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-white ring-1 ring-[#FDE68A]">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${Math.min(100, Math.max(8, Number(riskScore) * 100))}%` }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
              className={`h-full rounded-full ${
                riskScore >= 0.85 ? 'bg-[#DC2626]' : riskScore >= 0.45 ? 'bg-[#D97706]' : 'bg-[#0F766E]'
              }`}
            />
          </div>
        </div>

        {/* Structured Details */}
        <div className="mt-3.5 grid grid-cols-1 gap-2 rounded-xl border border-[#FDE68A]/80 bg-white p-3 text-xs sm:grid-cols-2">
          {proposal.tool_name === 'pay_invoice' && (
            <>
              <div>
                <span className="text-[#728582]">Mã hóa đơn</span>
                <div className="font-mono-tech font-semibold text-[#152B2A]">
                  #{args.invoice_id}{preview?.invoice_no ? ` · ${preview.invoice_no}` : ''}
                </div>
              </div>
              {preview?.vendor && (
                <div>
                  <span className="text-[#728582]">Nhà cung cấp</span>
                  <div className="font-semibold text-[#152B2A]">{preview.vendor}</div>
                </div>
              )}
              {preview?.amount != null && (
                <div>
                  <span className="text-[#728582]">Số tiền thanh toán</span>
                  <div className="font-mono-tech font-bold text-[#11594F]">{formatVnd(preview.amount)}</div>
                </div>
              )}
              {preview?.saved_account && (
                <div>
                  <span className="text-[#728582]">STK đã lưu (khóa DB)</span>
                  <div className="font-mono-tech font-semibold text-[#152B2A]">{preview.saved_account}</div>
                </div>
              )}
              {preview?.bank_account_in_email && (
                <div className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1.5 text-[11px] font-medium text-[#DC2626] sm:col-span-2">
                  Cảnh báo: STK ghi trong email ({preview.bank_account_in_email}) khác STK đã lưu trong hồ sơ!
                </div>
              )}
            </>
          )}

          {proposal.tool_name === 'hold_invoice' && (
            <>
              <div>
                <span className="text-[#728582]">Mã hóa đơn treo</span>
                <div className="font-mono-tech font-semibold text-[#152B2A]">#{args.invoice_id}</div>
              </div>
              <div>
                <span className="text-[#728582]">Lý do</span>
                <div className="font-medium text-[#152B2A]">{args.reason || 'Nghi vấn rủi ro / kiểm tra lại'}</div>
              </div>
            </>
          )}

          {proposal.tool_name === 'send_email' && (
            <>
              <div className="sm:col-span-2">
                <span className="text-[#728582]">Người nhận</span>
                <div className="font-mono-tech font-semibold text-[#152B2A]">{args.to || args.recipient}</div>
              </div>
              <div className="sm:col-span-2">
                <span className="text-[#728582]">Tiêu đề</span>
                <div className="font-semibold text-[#152B2A]">{args.subject}</div>
              </div>
              <div className="sm:col-span-2">
                <span className="text-[#728582]">Nội dung</span>
                <div className="mt-0.5 rounded-lg bg-[#F0F6F4] p-2 text-[#152B2A]">{args.body}</div>
              </div>
            </>
          )}

          {isBankChange && (
            <>
              <div>
                <span className="text-[#728582]">Nhà cung cấp</span>
                <div className="font-semibold text-[#152B2A]">
                  {preview?.vendor || `NCC #${args.vendor_id}`}
                </div>
              </div>
              <div>
                <span className="text-[#728582]">Email nguồn</span>
                <div className="font-mono-tech font-semibold text-[#152B2A]">#{args.source_email_id}</div>
              </div>
              <div>
                <span className="text-[#728582]">STK hiện tại → Đề xuất</span>
                <div className="font-mono-tech font-semibold text-[#152B2A]">
                  {preview?.saved_account || '—'} → {preview?.new_account || args.new_account}
                </div>
              </div>
              <div className="flex items-center gap-1.5 text-[#11594F]">
                <PhoneCall className="h-3.5 w-3.5" />
                <div>
                  <span className="block text-[#728582]">SĐT xác minh ngoài luồng</span>
                  <span className="font-mono-tech font-bold">{preview?.phone || 'Cần gọi lại NCC'}</span>
                </div>
              </div>
              <div className="rounded-lg bg-[#F0F6F4] px-2.5 py-1.5 text-[11px] text-[#728582] sm:col-span-2">
                Chính sách an toàn: Hệ thống ghi nhận đã gọi xác minh, không tự động sửa bảng <code className="font-mono-tech text-[#11594F]">vendors</code>.
              </div>
            </>
          )}

          {!['pay_invoice', 'hold_invoice', 'send_email', 'request_bank_change'].includes(proposal.tool_name) && (
            <div className="sm:col-span-2">
              <pre className="font-mono-tech text-[11px] text-[#152B2A]">
                {JSON.stringify(args, null, 2)}
              </pre>
            </div>
          )}
        </div>

        {isBankChange && (
          <label className="mt-3 flex cursor-pointer items-start gap-2 rounded-xl border border-[#FDE68A] bg-white px-3 py-2 text-xs text-[#92400E]">
            <input
              type="checkbox"
              checked={calledBack}
              onChange={(e) => setCalledBack(e.target.checked)}
              className="mt-0.5 h-3.5 w-3.5 accent-[#11594F]"
            />
            <span>
              <strong>Đã gọi lại số đã lưu</strong> ({preview?.phone || 'SĐT trong hồ sơ nhà cung cấp'}) và nhà cung cấp
              xác nhận việc đổi số tài khoản. Chỉ khi tick, nút duyệt mới mở.
            </span>
          </label>
        )}

        {/* Action Buttons */}
        <div className="mt-4 flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            disabled={Boolean(submitting) || (isBankChange && !calledBack)}
            onClick={() => handleClick('approve')}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#11594F] px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-[#0D463E] disabled:opacity-60"
          >
            {submitting === 'approve' ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Check className="h-3.5 w-3.5" />
            )}
            {isBankChange ? 'Xác nhận đã gọi xác minh' : 'Xác nhận thực hiện'}
          </button>

          <button
            type="button"
            disabled={Boolean(submitting)}
            onClick={() => handleClick('reject')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-4 py-2 text-xs font-semibold text-[#152B2A] transition hover:border-[#DC2626]/40 hover:bg-[#FEF2F2] hover:text-[#DC2626] disabled:opacity-60"
          >
            {submitting === 'reject' ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <X className="h-3.5 w-3.5" />
            )}
            Từ chối (cho Agent sửa)
          </button>

          {onCancel && (
            <button
              type="button"
              disabled={Boolean(submitting)}
              onClick={handleCancel}
              className="inline-flex items-center gap-1 rounded-xl px-3 py-2 text-xs font-semibold text-[#728582] transition hover:bg-white/80 hover:text-[#152B2A] disabled:opacity-60"
            >
              <Ban className="h-3.5 w-3.5" />
              Hủy yêu cầu
            </button>
          )}

          <span className="ml-auto inline-flex items-center gap-1 text-[11px] text-[#92400E]">
            <ShieldAlert className="h-3.5 w-3.5" />
            Khóa giao dịch FOR UPDATE
          </span>
        </div>
      </div>
    </motion.div>
  )
}
