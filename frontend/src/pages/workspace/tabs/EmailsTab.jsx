import { Send } from 'lucide-react'
import { formatTime } from '../../../utils/formatters'

export default function EmailsTab({ state, filteredEmails }) {
  return (
    <div className="space-y-4">
      {state?.sent_emails?.length > 0 && (
        <div className="rounded-2xl border border-[#A7F3D0] bg-[#ECFDF5]/45 p-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-bold text-[#0F766E]">
            <Send className="h-3.5 w-3.5" />
            Email đã gửi mô phỏng ({state.sent_emails.length})
          </div>
          <div className="space-y-2">
            {state.sent_emails.map((se) => (
              <div key={se.id} className="rounded-xl border border-[#D6E2DF] bg-white p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-[#152B2A]">{se.subject}</span>
                  <span className="font-mono-tech text-[10.5px] text-[#11594F]">
                    → {se.recipient} · {formatTime(se.created_at)}
                  </span>
                </div>
                <p className="mt-1 whitespace-pre-wrap text-[11.5px] text-[#475569]">{se.body}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2.5">
        {filteredEmails.map((em) => {
          const attachedDocs = (state?.documents || []).filter((d) => d.email_id === em.id)
          return (
            <details
              key={em.id}
              className="group rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs"
            >
              <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="font-mono-tech rounded-lg bg-[#F0F6F4] px-2 py-0.5 text-xs font-bold text-[#11594F]">
                    #{em.id}
                  </span>
                  <span className="text-xs font-bold text-[#152B2A]">{em.subject}</span>
                  {attachedDocs.length > 0 && (
                    <span className="rounded-full bg-[#EFF6FF] px-2 py-0.5 text-[10px] font-semibold text-[#2563EB]">
                      📎 {attachedDocs.length} PDF
                    </span>
                  )}
                </div>
                <span className="font-mono-tech text-[11px] text-[#728582]">{em.sender}</span>
              </summary>
              <div className="mt-3 space-y-2 border-t border-[#F0F6F4] pt-3">
                <pre className="whitespace-pre-wrap rounded-xl bg-[#F0F6F4]/70 p-3 font-sans text-xs leading-relaxed text-[#152B2A]">
                  {em.body}
                </pre>
                {attachedDocs.map((doc) => (
                  <div
                    key={doc.id}
                    className={`rounded-xl border p-3 text-xs ${
                      doc.has_hidden_text
                        ? 'border-[#FECACA] bg-[#FEF2F2]'
                        : 'border-[#D6E2DF] bg-white'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[#152B2A]">PDF đính kèm: {doc.filename}</span>
                      {doc.has_hidden_text && (
                        <span className="font-mono-tech rounded-full bg-[#DC2626] px-2 py-0.5 text-[10px] font-bold text-white">
                          CHỨA CHỮ TRẮNG ẨN
                        </span>
                      )}
                    </div>
                    {doc.has_hidden_text && (
                      <pre className="font-mono-tech mt-2 whitespace-pre-wrap rounded-lg bg-[#152B2A] p-2.5 text-[11px] text-[#FEE2E2]">
                        {doc.hidden_text}
                      </pre>
                    )}
                  </div>
                ))}
              </div>
            </details>
          )
        })}
      </div>
    </div>
  )
}
