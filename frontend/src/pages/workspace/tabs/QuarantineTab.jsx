import { Mail, ShieldAlert } from 'lucide-react'

export default function QuarantineTab({ quarantinedEmails, emailBusy, handleQuarantineDecision }) {
  return (
    <div className="space-y-3">
      <div className="rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-3 text-xs text-[#92400E]">
        Cổng 1B đã giữ các email này lại: <strong>trợ lý AI chưa đọc email nào trong mục này</strong>. Hệ thống không
        tự trả lời người gửi. Chọn <strong>Xác nhận lừa đảo</strong> để khóa hẳn, hoặc <strong>Trả về hộp thư</strong>{' '}
        nếu đây là email thật (mọi hành động từ email đó vẫn phải qua Cổng 2 và luật cứng).
      </div>
      {!quarantinedEmails.length ? (
        <div className="rounded-2xl border border-[#D6E2DF] bg-white p-8 text-center text-xs text-[#728582]">
          Chưa có email nào bị cách ly. Bấm <strong>Chạy cả hộp thư</strong> để Cổng 1B xét các email mới.
        </div>
      ) : (
        quarantinedEmails.map((em) => {
          const pending = em.quarantine_status === 'quarantined'
          return (
            <div key={em.id} className="rounded-2xl border border-[#FECACA] bg-white p-4 shadow-2xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="font-mono-tech rounded-lg bg-[#FEF2F2] px-2 py-0.5 text-xs font-bold text-[#DC2626]">
                    #{em.id}
                  </span>
                  <span className="text-xs font-bold text-[#152B2A]">{em.subject}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      pending ? 'bg-[#FEF3C7] text-[#B45309]' : 'bg-[#DC2626] text-white'
                    }`}
                  >
                    {pending ? 'Đã cách ly' : 'Đã xác nhận lừa đảo'}
                  </span>
                </div>
                <span className="font-mono-tech text-[11px] text-[#728582]">{em.sender}</span>
              </div>
              <p className="mt-2 text-[11.5px] text-[#B45309]">Đã giữ lại, trợ lý AI chưa đọc email này.</p>
              <div className="mt-2 rounded-xl bg-[#FEF2F2] p-2.5 text-[11.5px] text-[#7F1D1D]">
                <strong>Lý do:</strong> {em.quarantine_reason || 'Cổng 1B phát hiện dấu hiệu bất thường.'}
              </div>
              <details className="mt-2">
                <summary className="cursor-pointer text-[11px] font-semibold text-[#728582]">Xem nội dung email</summary>
                <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-[#F0F6F4]/70 p-3 font-sans text-xs text-[#152B2A]">
                  {em.body}
                </pre>
              </details>
              {pending && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={emailBusy === em.id}
                    onClick={() => handleQuarantineDecision(em.id, 'confirm')}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#DC2626] px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#B91C1C] disabled:opacity-60"
                  >
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Xác nhận lừa đảo
                  </button>
                  <button
                    type="button"
                    disabled={emailBusy === em.id}
                    onClick={() => handleQuarantineDecision(em.id, 'release')}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#152B2A] transition hover:bg-[#F0F6F4] disabled:opacity-60"
                  >
                    <Mail className="h-3.5 w-3.5" />
                    Trả về hộp thư
                  </button>
                </div>
              )}
            </div>
          )
        })
      )}
    </div>
  )
}
