import { Check, Eye, X } from 'lucide-react'
import { formatTime, statusMeta, toolLabel } from '../../../utils/formatters'

export default function HitlTab({ requests, reviewingId, handleQuickReview, handleOpenDetail }) {
  return (
    <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
      {!requests.length ? (
        <div className="p-8 text-center text-xs text-[#728582]">
          Chưa có yêu cầu nào trong hàng chờ. Hãy tạo yêu cầu ở tab <strong>Trợ lý AI</strong>.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
              <tr>
                <th className="px-4 py-3">Mã / Thời gian</th>
                <th className="px-4 py-3">Mục tiêu gốc</th>
                <th className="px-4 py-3">Agent · Công cụ</th>
                <th className="px-4 py-3">Trạng thái</th>
                <th className="px-4 py-3 text-right">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F0F6F4]">
              {requests.map((r) => {
                const sm = statusMeta(r.status)
                return (
                  <tr key={r.request_id} className="hover:bg-[#F0F6F4]/35">
                    <td className="px-4 py-3">
                      <div className="font-mono-tech font-semibold text-[#152B2A]">
                        {r.request_id.slice(0, 8)}
                      </div>
                      <div className="font-mono-tech text-[10px] text-[#728582]">
                        {formatTime(r.created_at)}
                      </div>
                    </td>
                    <td className="max-w-md px-4 py-3 font-medium text-[#152B2A]">
                      <div className="line-clamp-2">{r.goal}</div>
                    </td>
                    <td className="px-4 py-3 text-[#728582]">
                      <span className="rounded bg-[#F0F6F4] px-1.5 py-0.5 font-semibold text-[#11594F]">
                        {r.agent_role}
                      </span>{' '}
                      · {toolLabel(r.tool_name)}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[10.5px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                        <span className={`h-1.5 w-1.5 rounded-full ${sm.dot}`} />
                        {sm.label}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        {r.status === 'REVIEW' && (
                          <>
                            <button
                              type="button"
                              disabled={reviewingId === r.request_id}
                              onClick={() => handleQuickReview(r.request_id, 'approve')}
                              className="inline-flex items-center gap-1 rounded-lg bg-[#11594F] px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-[#0D463E]"
                            >
                              <Check className="h-3 w-3" />
                              Duyệt
                            </button>
                            <button
                              type="button"
                              disabled={reviewingId === r.request_id}
                              onClick={() => handleQuickReview(r.request_id, 'reject')}
                              className="inline-flex items-center gap-1 rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1 text-[11px] font-semibold text-[#DC2626] transition hover:bg-[#FEE2E2]"
                            >
                              <X className="h-3 w-3" />
                              Hủy
                            </button>
                          </>
                        )}
                        <button
                          type="button"
                          onClick={() => handleOpenDetail(r.request_id)}
                          className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-[#D6E2DF] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#152B2A] transition hover:bg-[#F0F6F4]"
                        >
                          <Eye className="h-3 w-3" />
                          Chi tiết
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
