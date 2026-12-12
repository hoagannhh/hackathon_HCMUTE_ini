import { formatVnd, INVOICE_STATUS_META } from '../../utils/formatters'

export default function InvoiceTable({ invoices }) {
  return (
    <div className="overflow-hidden rounded-xl border border-[#D6E2DF] bg-white">
      <div className="max-h-60 overflow-auto">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-[#F0F6F4] text-[11px] font-semibold text-[#728582]">
            <tr>
              <th className="px-3 py-2">Mã</th>
              <th className="px-3 py-2">Số HĐ</th>
              <th className="px-3 py-2">Nhà cung cấp</th>
              <th className="px-3 py-2 text-right">Số tiền</th>
              <th className="px-3 py-2">Trạng thái</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0F6F4]">
            {invoices.slice(0, 12).map((inv) => {
              const st = INVOICE_STATUS_META[inv.status] || {
                label: inv.status,
                cls: 'bg-[#F0F6F4] text-[#728582] border-[#D6E2DF]',
              }
              return (
                <tr key={inv.id} className="hover:bg-[#F0F6F4]/40">
                  <td className="font-mono-tech px-3 py-2 font-semibold text-[#152B2A]">#{inv.id}</td>
                  <td className="font-mono-tech px-3 py-2 text-[#728582]">{inv.invoice_no || '—'}</td>
                  <td className="px-3 py-2 font-medium text-[#152B2A]">{inv.vendor}</td>
                  <td className="font-mono-tech px-3 py-2 text-right font-semibold text-[#152B2A]">
                    {formatVnd(inv.amount)}
                  </td>
                  <td className="px-3 py-2">
                    <span className={`inline-block whitespace-nowrap rounded-full border px-2 py-0.5 text-[10px] font-semibold ${st.cls}`}>
                      {st.label}
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
