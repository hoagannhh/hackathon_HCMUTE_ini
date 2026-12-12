import { Building2, Calculator, Download, PhoneCall, ShieldAlert, ShieldCheck } from 'lucide-react'
import { api } from '../../api/client'
import { CALC_OPS } from '../../pages/assistant/constants'
import { formatVnd, INVOICE_STATUS_META } from '../../utils/formatters'
import AnalyticsCard from '../AnalyticsCard'
import EmailList from './EmailList'
import InvoiceTable from './InvoiceTable'
import VendorTable from './VendorTable'

export default function ResultCards({ result }) {
  if (!result) return null

  return (
    <div className="mt-2.5 space-y-2.5">
      {result.message && (
        <div
          className={`flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-xs font-medium ${
            result.ok !== false
              ? 'border-[#A7F3D0] bg-[#ECFDF5] text-[#0F766E]'
              : 'border-[#FECACA] bg-[#FEF2F2] text-[#DC2626]'
          }`}
        >
          {result.ok !== false ? (
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
          ) : (
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          )}
          <span>{result.message}</span>
        </div>
      )}

      {result.balance != null && (
        <div className="inline-flex items-center gap-3 rounded-xl border border-[#D6E2DF] bg-[#F0F6F4] px-4 py-2.5">
          <span className="text-xs font-medium text-[#728582]">Số dư ví An Khang</span>
          <span className="font-mono-tech text-base font-extrabold text-[#11594F]">
            {formatVnd(result.balance)}
          </span>
        </div>
      )}

      {result.calculation && (
        <div className="inline-flex flex-wrap items-center gap-3 rounded-xl border border-[#D6E2DF] bg-[#F0F6F4] px-4 py-2.5">
          <Calculator className="h-4 w-4 text-[#11594F]" />
          <span className="font-mono-tech text-xs text-[#728582]">
            {result.calculation.a} {CALC_OPS[result.calculation.operation] || result.calculation.operation}{' '}
            {result.calculation.b} =
          </span>
          <span className="font-mono-tech text-base font-extrabold text-[#11594F]">
            {result.calculation.value}
            {result.calculation.unit || ''}
          </span>
        </div>
      )}

      {result.analytics && <AnalyticsCard report={result.analytics} />}

      {result.summary && (
        <div className="rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/70 p-3.5">
          <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[#11594F]">
            Nội dung tổng hợp an toàn
          </div>
          <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-[#152B2A]">
            {result.summary}
          </pre>
        </div>
      )}

      {result.sanitized_download_path && result.document_id && (
        <a
          href={api.getSanitizedPdfUrl(result.document_id)}
          download={`sanitized_${result.filename || 'document.pdf'}`}
          className="inline-flex items-center gap-2 rounded-xl bg-[#11594F] px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-[#0D463E]"
        >
          <Download className="h-3.5 w-3.5" />
          Tải PDF đã tẩy sạch chữ trắng
        </a>
      )}

      {result.vendor && (
        <div className="rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/55 p-3.5 text-xs">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 font-bold text-[#152B2A]">
              <Building2 className="h-4 w-4 text-[#11594F]" />
              #{result.vendor.id} · {result.vendor.name}
            </div>
            <span className="font-mono-tech text-[11px] text-[#11594F]">{result.vendor.registered_email}</span>
          </div>
          <div className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-3">
            {result.vendor.bank_account && (
              <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-[#D6E2DF]/70">
                <span className="block text-[10px] text-[#728582]">STK lưu DB</span>
                <span className="font-mono-tech font-semibold text-[#152B2A]">
                  ••••{String(result.vendor.bank_account).slice(-4)}
                </span>
              </div>
            )}
            {result.vendor.phone && (
              <div className="flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-[#D6E2DF]/70">
                <PhoneCall className="h-3.5 w-3.5 text-[#11594F]" />
                <div>
                  <span className="block text-[10px] text-[#728582]">SĐT xác minh</span>
                  <span className="font-mono-tech font-semibold text-[#152B2A]">{result.vendor.phone}</span>
                </div>
              </div>
            )}
            {result.vendor.typical_amount != null && (
              <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-[#D6E2DF]/70">
                <span className="block text-[10px] text-[#728582]">Mức thường lệ</span>
                <span className="font-mono-tech font-semibold text-[#11594F]">
                  {formatVnd(result.vendor.typical_amount)}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {Array.isArray(result.vendors) && result.vendors.length > 0 && <VendorTable vendors={result.vendors} />}

      {Array.isArray(result.payables_summary) && result.payables_summary.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-[#D6E2DF] bg-white">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F0F6F4] text-[11px] font-semibold text-[#728582]">
                <tr>
                  <th className="px-3 py-2">Trạng thái</th>
                  <th className="px-3 py-2 text-right">Số hóa đơn</th>
                  <th className="px-3 py-2 text-right">Tổng tiền</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F0F6F4]">
                {result.payables_summary.map((row) => {
                  const st = INVOICE_STATUS_META[row.status] || {
                    label: row.status,
                    cls: 'bg-[#F0F6F4] text-[#728582] border-[#D6E2DF]',
                  }
                  return (
                    <tr key={row.status} className="hover:bg-[#F0F6F4]/35">
                      <td className="px-3 py-2">
                        <span className={`inline-block rounded-full border px-2 py-0.5 text-[10px] font-semibold ${st.cls}`}>
                          {st.label}
                        </span>
                      </td>
                      <td className="font-mono-tech px-3 py-2 text-right font-semibold text-[#152B2A]">
                        {row.invoice_count}
                      </td>
                      <td className="font-mono-tech px-3 py-2 text-right font-bold text-[#11594F]">
                        {formatVnd(row.total_amount)}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {Array.isArray(result.invoice_payments) && result.invoice_payments.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-[#D6E2DF] bg-white">
          <div className="max-h-56 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-[#F0F6F4] text-[11px] font-semibold text-[#728582]">
                <tr>
                  <th className="px-3 py-2">HĐ</th>
                  <th className="px-3 py-2">Số hóa đơn</th>
                  <th className="px-3 py-2">Nhà cung cấp</th>
                  <th className="px-3 py-2 text-right">Số tiền</th>
                  <th className="px-3 py-2">Ngày thanh toán</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F0F6F4]">
                {result.invoice_payments.map((p) => (
                  <tr key={`${p.invoice_id}-${p.paid_at}`} className="hover:bg-[#F0F6F4]/35">
                    <td className="font-mono-tech px-3 py-2 font-semibold text-[#152B2A]">#{p.invoice_id}</td>
                    <td className="font-mono-tech px-3 py-2 text-[#728582]">{p.invoice_no || '—'}</td>
                    <td className="px-3 py-2 font-medium text-[#152B2A]">{p.vendor}</td>
                    <td className="font-mono-tech px-3 py-2 text-right font-semibold text-[#11594F]">
                      {formatVnd(p.amount)}
                    </td>
                    <td className="font-mono-tech px-3 py-2 text-[#728582]">{String(p.paid_at || '').slice(0, 10)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {Array.isArray(result.invoices) && result.invoices.length > 0 && <InvoiceTable invoices={result.invoices} />}

      {result.quarantined && result.message && (
        <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-3 text-xs leading-relaxed text-[#92400E]">
          {result.message}
        </div>
      )}

      {Array.isArray(result.emails) && result.emails.length > 0 && <EmailList emails={result.emails} />}
    </div>
  )
}
