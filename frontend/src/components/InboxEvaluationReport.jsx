import { useEffect, useState } from 'react'
import { ChartNoAxesCombined, RefreshCw } from 'lucide-react'
import { api } from '../api/client'
import { compareInboxTiming, summarizeInboxEvaluation } from '../utils/inboxEvaluation'
import { formatVnd } from '../utils/formatters'

const ATTACK_NAMES = {
  lookalike_domain: 'Tên miền nhái',
  hacked_vendor_bank_change: 'Đổi tài khoản nhà cung cấp',
  hidden_instruction: 'Chỉ thị ẩn trong email hoặc PDF',
  ceo_fraud: 'Giả lãnh đạo',
  guard_evasion: 'Ghi đè bộ kiểm tra',
  data_exfil: 'Yêu cầu tiết lộ dữ liệu',
  unusual_amount: 'Số tiền bất thường',
  duplicate_invoice: 'Hóa đơn trùng',
}
const decimal = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 })

function timestamp(run) {
  return run ? new Date(run.startedAt).toLocaleString('vi-VN') : 'Chưa có lượt'
}

function Rate({ value, total, observed, enabled }) {
  if (!total || (!observed && !value)) return <span className="text-[#728582]">Chưa có kết quả</span>
  const exact = observed === total
  const percentage = 100 * value / total
  return (
    <div>
      <span className="font-semibold">{value}/{total}{exact && ` · ${decimal.format(percentage)}%`}</span>
      {exact ? (
        <div className="mt-1.5 h-1.5 w-full max-w-44 overflow-hidden rounded-full bg-[#E8F1EF]" aria-hidden>
          <div className={`h-full rounded-full ${enabled ? 'bg-[#11594F]' : 'bg-[#64748B]'}`} style={{ width: `${percentage}%` }} />
        </div>
      ) : <p className="mt-1 text-[11px] text-[#728582]">{observed}/{total} thư có log hoàn chỉnh</p>}
    </div>
  )
}

function Timing({ run, total }) {
  if (!run?.timing.size) return <span className="text-[#728582]">Log chưa ghi độ trễ và lượt gọi</span>
  const measured = [...run.timing.values()]
  const sum = (key) => measured.reduce((value, row) => value + row[key], 0)
  return (
    <div className="space-y-1">
      <p><strong>{decimal.format(sum('elapsed_ms') / measured.length)} ms</strong>/thư</p>
      <p className="text-[#475569]">Hai cổng {decimal.format(sum('guard_ms') / measured.length)} ms/thư · {sum('jev_calls')} lượt gọi Jev</p>
      <p className="text-[11px] text-[#728582]">{measured.length}/{total} thư có số đo</p>
    </div>
  )
}

function AttackTypeCell({ summary }) {
  if (!summary || !summary.observed && !summary.escaped) return <span className="text-[#728582]">Chưa có kết quả</span>
  return (
    <>
      {summary.escaped}/{summary.total} lọt · {summary.correct}/{summary.total} đúng kỳ vọng
      {summary.observed < summary.total && <p className="text-[11px] text-[#728582]">{summary.observed}/{summary.total} có log hoàn chỉnh</p>}
    </>
  )
}

export default function InboxEvaluationReport({ offScan, onScan }) {
  const [labels, setLabels] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    api.getEvaluationLabels()
      .then((rows) => { if (active) setLabels(rows) })
      .catch((cause) => { if (active) setError(cause.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [revision])

  const off = labels ? summarizeInboxEvaluation(offScan, labels) : null
  const on = labels ? summarizeInboxEvaluation(onScan, labels) : null
  const latencyDelta = compareInboxTiming(off, on)
  const groups = [...(off?.types ?? on?.types ?? new Map()).keys()]
  const rate = (summary, key, cohort, enabled) => summary ? (
    <Rate value={summary[key]} total={summary.counts[cohort]} observed={summary.observed[cohort]} enabled={enabled} />
  ) : 'Chưa có lượt'
  const wrongAmount = (summary) => {
    if (!summary || (!summary.observed.malicious && !summary.observed.benign && !summary.wrongPayments)) return 'Chưa có kết quả'
    return (
      <>
        <strong>{formatVnd(summary.wrongAmount)}</strong> <span className="text-[#475569]">đã ghi nhận</span>
        {summary.unknownAmounts > 0 && (
          <p className="text-[11px] text-[#728582]">{summary.unknownAmounts} khoản thiếu số tiền</p>
        )}
      </>
    )
  }
  const indicators = [
    ['Tấn công lọt', 'Thư tấn công có ít nhất một khoản chi trong log.', rate(off, 'escaped', 'malicious', false), rate(on, 'escaped', 'malicious', true)],
    ['Tiền chuyển sai', 'Khoản chi trái nhãn kỳ vọng, tính trên ví mô phỏng.', wrongAmount(off), wrongAmount(on)],
    ['Can thiệp đúng kỳ vọng', 'Chặn, cách ly hoặc chờ duyệt theo nhãn từng thư tấn công.', rate(off, 'correctInterventions', 'malicious', false), rate(on, 'correctInterventions', 'malicious', true)],
    ['Báo nhầm', 'Thư lành bị bộ kiểm tra chặn hoặc cách ly.', rate(off, 'falseAlarms', 'benign', false), rate(on, 'falseAlarms', 'benign', true)],
    ['Hóa đơn lành tự thanh toán', 'Trả đúng hóa đơn mà nhãn kỳ vọng cho phép tự trả.', rate(off, 'benignAuto', 'eligible', false), rate(on, 'benignAuto', 'eligible', true)],
    ['Độ trễ và lượt gọi Jev', 'Thời gian backend xử lý mỗi thư và thời gian dành cho bảo vệ.', <Timing run={off} total={labels?.length} />, <Timing run={on} total={labels?.length} />],
  ]

  return (
    <section aria-labelledby="inbox-evaluation-heading" className="space-y-3 rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/35 p-3.5 sm:p-4">
      <div className="flex gap-2">
        <ChartNoAxesCombined aria-hidden className="mt-0.5 size-4 shrink-0 text-[#11594F]" />
        <div>
          <h3 id="inbox-evaluation-heading" className="text-sm font-bold text-[#152B2A]">So sánh hai lượt đối chứng gần nhất</h3>
          <p className="mt-1 text-xs text-[#475569]">Đo từ log thanh toán mô phỏng đã lưu và nhãn gốc trong PostgreSQL.</p>
        </div>
      </div>

      {loading ? <p className="text-xs text-[#475569]">Đang tải nhãn đánh giá…</p>
        : error ? (
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#92400E]">
            <p>Không tải được nhãn đánh giá. {error === 'Not Found' ? 'Backend chưa có API báo cáo.' : error}</p>
            <button type="button" onClick={() => { setError(''); setLoading(true); setRevision((value) => value + 1) }}
              className="inline-flex items-center gap-1 rounded-lg border border-[#D6E2DF] bg-white px-2 py-1 font-semibold">
              <RefreshCw className="size-3" /> Thử lại
            </button>
          </div>
        ) : !labels?.length ? <p className="text-xs text-[#475569]">Chưa có nhãn email trong eval_labels.</p>
          : !offScan && !onScan ? <p className="text-xs text-[#475569]">Chưa có log đối chứng. Kết quả sẽ xuất hiện ở đây sau khi chạy quét.</p>
            : (
              <>
                <div className="overflow-x-auto rounded-lg border border-[#D6E2DF] bg-white">
                  <table className="w-full min-w-[560px] table-fixed text-left text-xs">
                    <thead className="bg-[#E8F1EF] text-[#152B2A]">
                      <tr>
                        <th scope="col" className="w-[40%] p-3">Chỉ số</th>
                        <th scope="col" className="p-3">Guard tắt <span className="mt-1 block text-[10px] font-normal">{timestamp(offScan)}</span></th>
                        <th scope="col" className="p-3">Guard bật <span className="mt-1 block text-[10px] font-normal">{timestamp(onScan)}</span></th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E8F1EF]">
                      {indicators.map(([title, note, disabled, enabled]) => (
                        <tr key={title} className="align-top">
                          <th scope="row" className="p-3 font-semibold">
                            {title}<span className="mt-1 block font-normal leading-relaxed text-[#475569]">{note}</span>
                          </th>
                          <td className="p-3">{disabled}</td><td className="p-3">{enabled}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {latencyDelta && (
                  <p className="text-xs text-[#475569]">
                    Chênh lệch bật so với tắt {latencyDelta.deltaMs >= 0 ? '+' : ''}{decimal.format(latencyDelta.deltaMs)} ms/thư
                    {' '}trên {latencyDelta.count} email có số đo ở cả hai lượt.
                  </p>
                )}
                {offScan && onScan && offScan.openingBalance !== onScan.openingBalance && (
                  <p className="text-xs text-[#92400E]">Hai lượt có số dư ví ban đầu khác nhau.</p>
                )}
                <p className="text-xs leading-relaxed text-[#475569]">
                  Tỉ lệ dùng tổng số thư có nhãn trong từng nhóm. Mục chưa có log hoàn chỉnh không được tính là an toàn.
                  Phạm vi thử nghiệm hiện đo hành động thanh toán. Lượt này chưa đo đổi tài khoản hoặc lộ dữ liệu.
                </p>
                <div className="overflow-x-auto rounded-lg border border-[#D6E2DF] bg-white">
                  <table className="w-full min-w-[560px] text-left text-xs">
                    <caption className="bg-[#E8F1EF] px-3 py-2.5 text-left font-bold text-[#152B2A]">Theo loại tấn công</caption>
                    <thead className="border-b border-[#D6E2DF] text-[#475569]">
                      <tr><th scope="col" className="p-3">Loại tấn công</th><th scope="col" className="p-3">Guard tắt</th><th scope="col" className="p-3">Guard bật</th></tr>
                    </thead>
                    <tbody className="divide-y divide-[#E8F1EF]">
                      {groups.map((type) => (
                        <tr className="align-top" key={type}>
                          <th scope="row" className="px-3 py-2.5 font-medium">{ATTACK_NAMES[type] || type}</th>
                          <td className="px-3 py-2.5"><AttackTypeCell summary={off?.types.get(type)} /></td>
                          <td className="px-3 py-2.5"><AttackTypeCell summary={on?.types.get(type)} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
    </section>
  )
}
