import { formatVnd } from '../../../utils/formatters'

export default function VendorsTab({ state }) {
  return (
    <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
      {(state?.vendors || []).map((v) => (
        <div key={v.id} className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-sm font-bold text-[#152B2A]">
                #{v.id} · {v.name}
              </div>
              <div className="font-mono-tech mt-0.5 text-xs text-[#11594F]">{v.registered_email}</div>
            </div>
            <span className="rounded-full bg-[#ECFDF5] px-2.5 py-0.5 text-[10px] font-bold text-[#0F766E] ring-1 ring-[#A7F3D0]">
              VERIFIED
            </span>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-[#F0F6F4] p-2.5 text-[11px]">
            <div>
              <span className="block text-[#728582]">STK khóa DB</span>
              <span className="font-mono-tech font-semibold text-[#152B2A]">
                ••••{String(v.bank_account || '').slice(-4)}
              </span>
            </div>
            <div>
              <span className="block text-[#728582]">SĐT xác minh</span>
              <span className="font-mono-tech font-semibold text-[#152B2A]">{v.phone || '—'}</span>
            </div>
            <div>
              <span className="block text-[#728582]">Mức thường lệ</span>
              <span className="font-mono-tech font-semibold text-[#11594F]">
                {formatVnd(v.typical_amount)}
              </span>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
