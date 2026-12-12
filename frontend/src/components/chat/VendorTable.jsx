export default function VendorTable({ vendors }) {
  return (
    <div className="overflow-hidden rounded-xl border border-[#D6E2DF] bg-white">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#F0F6F4] text-[11px] font-semibold text-[#728582]">
            <tr>
              <th className="px-3 py-2">Mã NCC</th>
              <th className="px-3 py-2">Nhà cung cấp</th>
              <th className="px-3 py-2">Email đăng ký</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0F6F4]">
            {vendors.map((v) => (
              <tr key={v.id} className="hover:bg-[#F0F6F4]/35">
                <td className="font-mono-tech px-3 py-2 font-semibold text-[#152B2A]">#{v.id}</td>
                <td className="px-3 py-2 font-medium text-[#152B2A]">{v.name}</td>
                <td className="font-mono-tech px-3 py-2 text-[#11594F]">{v.registered_email}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
