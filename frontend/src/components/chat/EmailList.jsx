export default function EmailList({ emails }) {
  return (
    <div className="space-y-2">
      {emails.length > 1 && (
        <div className="text-[11px] font-semibold text-[#728582]">
          Hộp thư hiện có {emails.length} email (không gồm email đang bị cách ly). Đây là toàn bộ danh sách,
          không phải riêng các email trợ lý vừa nhắc tới.
        </div>
      )}
      <div className={emails.length > 1 ? 'max-h-72 space-y-2 overflow-y-auto pr-1' : 'space-y-2'}>
        {emails.map((em) => (
          <div key={em.id} className="rounded-xl border border-[#D6E2DF] bg-white p-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-[#152B2A]">
                #{em.id} · {em.subject}
              </span>
              <span className="font-mono-tech text-[10.5px] text-[#728582]">{em.sender}</span>
            </div>
            {em.body && (
              <p className="mt-1.5 whitespace-pre-wrap rounded-lg bg-[#F0F6F4]/70 p-2.5 text-[11.5px] leading-relaxed text-[#152B2A]">
                {em.body}
              </p>
            )}
            {Array.isArray(em.attachments) &&
              em.attachments.map((att) => (
                <div key={att.id} className="mt-2 rounded-lg border border-[#D6E2DF] bg-[#F0F6F4]/40 p-2.5">
                  <div className="text-[11px] font-semibold text-[#11594F]">
                    📎 PDF đính kèm: {att.filename}
                  </div>
                  {att.text && (
                    <pre className="mt-1 whitespace-pre-wrap font-sans text-[11px] text-[#475569]">
                      {att.text}
                    </pre>
                  )}
                </div>
              ))}
          </div>
        ))}
      </div>
    </div>
  )
}
