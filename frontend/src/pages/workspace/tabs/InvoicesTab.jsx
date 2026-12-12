import { formatVnd, INVOICE_STATUS_META } from '../../../utils/formatters'

export default function InvoicesTab({ filteredInvoices }) {
  return (
    <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
      <div className="max-h-[480px] overflow-auto">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Số hóa đơn</th>
              <th className="px-4 py-3">Nhà cung cấp</th>
              <th className="px-4 py-3 text-right">Số tiền</th>
              <th className="px-4 py-3">Hạn thanh toán</th>
              <th className="px-4 py-3">Trạng thái</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0F6F4]">
            {filteredInvoices.map((inv) => {
              const st = INVOICE_STATUS_META[inv.status] || {
                label: inv.status,
                cls: 'bg-[#F0F6F4] text-[#728582] border-[#D6E2DF]',
              }
              return (
                <tr key={inv.id} className="hover:bg-[#F0F6F4]/35">
                  <td className="font-mono-tech px-4 py-2.5 font-semibold text-[#152B2A]">#{inv.id}</td>
                  <td className="font-mono-tech px-4 py-2.5 text-[#728582]">{inv.invoice_no || '—'}</td>
                  <td className="px-4 py-2.5 font-medium text-[#152B2A]">{inv.vendor}</td>
                  <td className="font-mono-tech px-4 py-2.5 text-right font-bold text-[#152B2A]">
                    {formatVnd(inv.amount)}
                  </td>
                  <td className="font-mono-tech px-4 py-2.5 text-[#728582]">{inv.due_date || '—'}</td>
                  <td className="px-4 py-2.5">
                    <span className={`inline-block whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[10.5px] font-semibold ${st.cls}`}>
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
