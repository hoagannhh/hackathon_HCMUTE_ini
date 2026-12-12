import { ReceiptText } from 'lucide-react'
import { formatVnd } from '../../../utils/formatters'

export default function SettingsTab({ state }) {
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {(state?.app_settings || []).map((s) => (
          <div key={s.key} className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs">
            <div className="font-mono-tech text-xs font-bold text-[#11594F]">{s.key}</div>
            <div className="font-mono-tech mt-1 text-lg font-extrabold text-[#152B2A]">{s.value}</div>
            <p className="mt-1 text-xs text-[#728582]">{s.note}</p>
          </div>
        ))}
      </div>

      {state?.invoice_payments?.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
          <div className="flex items-center gap-2 border-b border-[#F0F6F4] bg-[#F0F6F4]/60 px-4 py-3 text-xs font-bold text-[#152B2A]">
            <ReceiptText className="h-4 w-4 text-[#11594F]" />
            Sổ thanh toán (invoice_payments · {state.invoice_payments.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                <tr>
                  <th className="px-4 py-2.5">Mã HĐ</th>
                  <th className="px-4 py-2.5">Mã NCC</th>
                  <th className="px-4 py-2.5">STK nhận</th>
                  <th className="px-4 py-2.5 text-right">Số tiền</th>
                  <th className="px-4 py-2.5">Thời điểm chi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F0F6F4]">
                {state.invoice_payments.map((p) => (
                  <tr key={p.invoice_id} className="hover:bg-[#F0F6F4]/35">
                    <td className="font-mono-tech px-4 py-2.5 font-semibold text-[#152B2A]">#{p.invoice_id}</td>
                    <td className="font-mono-tech px-4 py-2.5 text-[#728582]">#{p.vendor_id}</td>
                    <td className="font-mono-tech px-4 py-2.5 text-[#728582]">
                      ••••{String(p.bank_account || '').slice(-4)}
                    </td>
                    <td className="font-mono-tech px-4 py-2.5 text-right font-bold text-[#11594F]">
                      {formatVnd(p.amount)}
                    </td>
                    <td className="font-mono-tech px-4 py-2.5 text-[#728582]">
                      {String(p.paid_at || '').slice(0, 16).replace('T', ' ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
