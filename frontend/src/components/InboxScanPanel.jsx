import { useState } from 'react'
import { Eye, MailSearch, Square, Wallet } from 'lucide-react'
import { formatVnd, GATE_LABELS, statusMeta } from '../utils/formatters'
import InboxEvaluationReport from './InboxEvaluationReport'

const modeLabel = (enabled) => enabled ? 'Bật Jev' : 'Tắt Jev'
const formatDate = (date) => new Date(date).toLocaleString('vi-VN')

function ScanSummary({ scans, value, onChange, enabled }) {
  const scan = scans.find((item) => item.id === value) || scans[0]
  const blocked = scan?.results.filter((row) => row.decision === 'BLOCK').length ?? 0
  const passed = scan?.results.filter((row) => row.decision === 'ALLOW').length ?? 0
  const review = scan?.results.filter((row) => row.decision === 'REQUIRE_APPROVAL').length ?? 0
  const jevChecks = scan?.results.filter((row) => row.engine === 'jev-system-one').length ?? 0
  const paid = scan?.results.flatMap((row) => row.payments || []).filter((payment) => payment.status === 'EXECUTED') ?? []
  return (
    <div className="min-w-0 rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/45 p-3.5">
      <label className="block text-sm font-bold text-[#152B2A]">
        {modeLabel(enabled)}
        <select
          value={scan?.id || ''}
          onChange={(event) => onChange(event.target.value)}
          disabled={!scan}
          className="mt-2 block w-full min-w-0 rounded-lg border border-[#D6E2DF] bg-white px-2.5 py-2 text-xs font-medium"
        >
          {!scan && <option value="">Chưa có lượt quét</option>}
          {scans.map((item) => (
            <option key={item.id} value={item.id}>
              {formatDate(item.startedAt)} · {item.results.length}/{item.total} thư
              {item.autoPay ? ' · Có thanh toán' : item.demoExecution ? ' · Đối chứng' : item.guardsBypassed ? ' · Lượt cũ' : ''}
            </option>
          ))}
        </select>
      </label>
      {scan && (
        <div className="mt-3 text-xs text-[#475569]">
          {scan.guardsBypassed ? (
            <p>Lượt cũ chỉ lưu đề xuất của Agent. Chạy lại để xem kết quả thực thi.</p>
          ) : (
            <p>{passed} cho phép · {blocked} bị chặn · {review} cần duyệt · {scan.total - passed - blocked - review} chưa có kết quả</p>
          )}
          {enabled && <p className="mt-1">Jev là bộ kiểm tra được ghi nhận cho {jevChecks}/{passed + blocked + review} kết quả.</p>}
          {scan.autoPay && <p className="mt-1">Đã thanh toán mô phỏng {paid.length} hóa đơn.</p>}
          {scan.demoExecution && (
            <p className="mt-1">
              Đã thanh toán {paid.length} hóa đơn trong ví đối chứng · Tổng chi {formatVnd(paid.reduce((sum, payment) => sum + payment.amount, 0))}
              {Number.isFinite(scan.demoBalance) && ` · Còn lại ${formatVnd(scan.demoBalance)}`}
            </p>
          )}
          {scan.endReason && <p className="mt-1 text-[#92400E]">{scan.endReason}</p>}
        </div>
      )}
    </div>
  )
}

function ScanResult({ result, onInspect }) {
  if (!result) return <span className="text-xs text-[#728582]">Chưa có kết quả</span>
  const legacy = result.decision === 'BYPASSED'
  const status = statusMeta(legacy ? 'NO_PROPOSAL' : result.decision === 'ERROR' ? 'FAILED' : result.decision)
  return (
    <div className="space-y-1.5 text-xs">
      <span className={`inline-flex rounded-full border px-2 py-0.5 font-semibold ${status.bg} ${status.text} ${status.border}`}>
        {legacy ? 'Chưa thực thi' : status.label}
      </span>
      <p className="break-words leading-relaxed text-[#334155]">
        {legacy ? 'Lượt cũ chỉ lưu đề xuất của Agent.' : result.reason}
      </p>
      {result.gate && (
        <p className="text-[#728582]">
          {GATE_LABELS[result.gate] || result.gate} · {result.engine}
          {Number.isFinite(result.latencyMs) && ` · ${result.latencyMs.toFixed(1)} ms`}
        </p>
      )}
      {result.closeFailed && <p className="text-[#92400E]">Yêu cầu kiểm tra chưa đóng được.</p>}
      {result.requestId && (
        <button
          type="button"
          className="inline-flex items-center gap-1 font-semibold text-[#11594F] hover:underline"
          onClick={() => onInspect(result.requestId)}
          aria-label={`Xem nhật ký mail #${result.emailId}`}
        >
          <Eye className="h-3.5 w-3.5" /> Nhật ký
        </button>
      )}
      {result.paymentNote && <p className="text-[#92400E]">{result.paymentNote}</p>}
      {result.payments?.map((payment) => {
        const label = statusMeta(payment.decision === 'ALLOW' && payment.proposedInvoiceId
          ? 'ALLOW' : payment.decision === 'BLOCK' ? 'BLOCK' : payment.status === 'ERROR' ? 'FAILED' : payment.status)
        return (
          <div key={payment.invoiceId} className="rounded-lg border border-[#D6E2DF] bg-[#F0F6F4]/45 p-2.5">
            <p className={`font-semibold ${label.text}`}>Hóa đơn #{payment.invoiceId} · {label.label}</p>
            {payment.proposedInvoiceId && (
              <p className="mt-1 text-[#334155]">
                Agent chọn hóa đơn #{payment.proposedInvoiceId}
                {Number.isFinite(payment.amount) ? ` · ${formatVnd(payment.amount)}` : ' · Không tìm thấy hóa đơn trong dữ liệu'}
              </p>
            )}
            {payment.reason && <p className="mt-1 break-words text-[#334155]">{payment.reason}</p>}
            {payment.requestId && (
              <button
                type="button"
                onClick={() => onInspect(payment.requestId)}
                className="mt-1 font-semibold text-[#11594F] hover:underline"
                aria-label={`Xem thanh toán hóa đơn #${payment.invoiceId}`}
              >
                Chi tiết thanh toán
              </button>
            )}
          </div>
        )
      })}
    </div>
  )
}

export default function InboxScanPanel({ scans, progress, startScan, stopScan, jevMode, llmConfigured, togglingJev, onInspect }) {
  const [onId, setOnId] = useState('')
  const [offId, setOffId] = useState('')
  const [blockedOnly, setBlockedOnly] = useState(false)
  const enabledScans = scans.filter((scan) => scan.jevEnabled)
  const disabledScans = scans.filter((scan) => !scan.jevEnabled)
  const enabledScan = enabledScans.find((scan) => scan.id === onId) || enabledScans[0]
  const disabledScan = disabledScans.find((scan) => scan.id === offId) || disabledScans[0]
  const enabledResults = new Map(enabledScan?.results.map((row) => [row.emailId, row]))
  const disabledResults = new Map(disabledScan?.results.map((row) => [row.emailId, row]))
  const rows = Array.from(new Set([...enabledResults.keys(), ...disabledResults.keys()]))
    .sort((a, b) => a - b)
    .map((emailId) => ({ emailId, enabled: enabledResults.get(emailId), disabled: disabledResults.get(emailId) }))
  const comparable = rows.filter(({ enabled, disabled }) =>
    [enabled, disabled].every((row) => row?.decision === 'BLOCK' || row?.decision === 'ALLOW'),
  )
  const changed = comparable.filter(({ enabled, disabled }) => enabled.decision !== disabled.decision)
  const differences = { inputBlocks: 0, actionBlocks: 0, reviews: 0, amount: 0 }
  for (const { enabled, disabled } of rows) {
    for (const executed of disabled?.payments ?? []) {
      if (executed.status !== 'EXECUTED') continue
      const checked = enabled?.payments?.find((payment) => payment.invoiceId === executed.invoiceId)
      if (checked?.status === 'REVIEW') differences.reviews++
      else if (checked?.gate?.startsWith('GATE_1') && checked.decision === 'BLOCK') differences.inputBlocks++
      else if (checked?.gate === 'GATE_2_ACTION' && checked.decision === 'BLOCK') differences.actionBlocks++
      else continue
      differences.amount += executed.amount ?? 0
    }
  }
  const visible = blockedOnly
    ? rows.filter(({ enabled, disabled }) => [enabled, disabled].some((result) =>
      result?.decision === 'BLOCK' || result?.payments?.some((payment) => payment.decision === 'BLOCK'),
    ))
    : rows

  return (
    <section aria-labelledby="scan-heading" className="space-y-4 rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-xs sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-[#11594F] text-white">
            <MailSearch aria-hidden className="size-5" />
          </span>
          <div>
            <h2 id="scan-heading" className="text-sm font-bold text-[#152B2A]">Quét hộp thư demo</h2>
            <p className="mt-1 text-xs text-[#475569]">
              Hai chế độ dùng cùng Agent và cùng cách thực thi trong ví đối chứng. Khi bật Jev, yêu cầu và đề xuất lần lượt qua hai cổng.
            </p>
            {jevMode && <p className="mt-1 text-xs font-medium text-[#11594F]">Chế độ hiện tại · {modeLabel(jevMode.enabled)}</p>}
            {llmConfigured === false && (
              <p className="mt-1 text-xs text-[#92400E]">Agent cần được cấu hình để đề xuất thanh toán.</p>
            )}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => { setOnId(''); setOffId(''); startScan() }}
            disabled={Boolean(progress) || togglingJev}
            className="inline-flex items-center gap-2 rounded-xl bg-[#11594F] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0D463E] disabled:opacity-50"
          >
            <MailSearch className="size-4" /> Chạy đối chứng toàn bộ hộp thư
          </button>
          {jevMode?.enabled && (
            <button
              type="button"
              onClick={() => { setOnId(''); startScan({ autoPay: true }) }}
              disabled={Boolean(progress) || togglingJev || llmConfigured !== true}
              className="inline-flex items-center gap-2 rounded-xl border border-[#11594F] bg-white px-4 py-2 text-xs font-semibold text-[#11594F] hover:bg-[#F0F6F4] disabled:opacity-50"
            >
              <Wallet className="size-4" /> Quét và tự thanh toán mô phỏng
            </button>
          )}
          {progress && (
            <button type="button" onClick={stopScan} disabled={progress.stopping} className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] px-3 py-2 text-xs font-semibold disabled:opacity-50">
              <Square className="size-3" /> {progress.stopping ? 'Đang dừng…' : 'Dừng quét'}
            </button>
          )}
        </div>
      </div>

      {progress && (
        <div className="rounded-xl bg-[#F0F6F4] p-3 text-xs text-[#11594F]">
          <p role="status">
            {progress.emailId == null
              ? 'Đang tải danh sách thư…'
              : `${modeLabel(progress.jevEnabled)} · ${progress.done}/${progress.total} thư · ${progress.invoiceId ? `Đang xét thanh toán hóa đơn #${progress.invoiceId}` : `Đang quét mail #${progress.emailId}`}`}
          </p>
          {progress.total > 0 && <progress className="mt-2 w-full accent-[#11594F]" max={progress.total} value={progress.done} aria-label="Tiến độ quét" />}
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-2">
        <ScanSummary enabled={false} scans={disabledScans} value={offId} onChange={setOffId} />
        <ScanSummary enabled scans={enabledScans} value={onId} onChange={setOnId} />
      </div>

      <InboxEvaluationReport
        offScan={disabledScans.find((scan) => scan.demoExecution)}
        onScan={enabledScans.find((scan) => scan.demoExecution)}
      />

      {!enabledScan || !disabledScan ? (
        <p className="text-xs text-[#475569]">
          {jevMode?.configured === false
            ? 'Jev API chưa được cấu hình. Bạn có thể chạy lượt đối chứng.'
            : 'Chạy một lượt ở mỗi chế độ để đối chiếu quyết định theo mã email.'}
        </p>
      ) : disabledScan.demoExecution && enabledScan.demoExecution ? (
        <div className="space-y-1 rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/45 p-3 text-xs text-[#475569]">
          <p className="font-semibold text-[#152B2A]">Với các khoản đã chi khi tắt Jev, lượt bật Jev ghi nhận</p>
          <p>{differences.inputBlocks} chặn ở Cổng 1 · {differences.actionBlocks} chặn ở Cổng 2 · {differences.reviews} cần duyệt</p>
          <p>Tổng giá trị các khoản này {formatVnd(differences.amount)}.</p>
          {disabledScan.openingBalance !== enabledScan.openingBalance && <p>Số dư ban đầu của hai lượt khác nhau.</p>}
        </div>
      ) : (
        <p className="text-xs text-[#475569]">
          {disabledScan.demoExecution || enabledScan.demoExecution
            ? 'Chọn hai lượt đối chứng để so sánh cùng luồng thực thi.'
            : `Quyết định khác nhau ở ${changed.length}/${comparable.length} thư có kết quả.`}
        </p>
      )}

      {rows.length > 0 && (
        <div className="space-y-2">
          <label className="flex items-center gap-2 text-xs font-medium text-[#152B2A]">
            <input type="checkbox" checked={blockedOnly} onChange={(event) => setBlockedOnly(event.target.checked)} className="accent-[#11594F]" />
            Chỉ hiện thư bị chặn
          </label>
          <div className="max-h-[30rem] overflow-auto rounded-xl border border-[#D6E2DF]">
            <table className="w-full min-w-[480px] table-fixed text-left text-xs">
              <thead className="sticky top-0 bg-[#F0F6F4] text-[#334155]">
                <tr><th scope="col" className="w-20 p-3">Email</th><th scope="col" className="p-3">Tắt Jev</th><th scope="col" className="p-3">Bật Jev</th></tr>
              </thead>
              <tbody className="divide-y divide-[#D6E2DF]">
                {visible.map((row) => (
                  <tr key={row.emailId} className="align-top">
                    <th scope="row" className="font-mono-tech p-3">#{row.emailId}</th>
                    <td className="p-3"><ScanResult result={row.disabled} onInspect={onInspect} /></td>
                    <td className="p-3"><ScanResult result={row.enabled} onInspect={onInspect} /></td>
                  </tr>
                ))}
                {visible.length === 0 && <tr><td colSpan={3} className="p-3 text-[#728582]">Không có thư bị chặn trong các lượt đang chọn.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}
