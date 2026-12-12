import { RotateCcw } from 'lucide-react'

export default function WorkspaceHeader({ resetConfirm, setResetConfirm, resetting, handleReset }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-[#152B2A]">
          Hoạt động & Dữ liệu Kế toán An Khang
        </h1>
        <p className="text-xs text-[#728582]">
          Giám sát hàng chờ phê duyệt HITL, bảng PostgreSQL trực tiếp và cấu hình chính sách Cổng 2
        </p>
      </div>
      <div className="flex items-center gap-2">
        {!resetConfirm ? (
          <button
            type="button"
            onClick={() => setResetConfirm(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3.5 py-2 text-xs font-semibold text-[#152B2A] transition hover:border-[#DC2626]/40 hover:bg-[#FEF2F2] hover:text-[#DC2626]"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Khôi phục dữ liệu demo
          </button>
        ) : (
          <div className="flex items-center gap-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs">
            <span className="font-semibold text-[#DC2626]">Reset toàn bộ DB?</span>
            <button
              type="button"
              disabled={resetting}
              onClick={handleReset}
              className="rounded-lg bg-[#DC2626] px-2.5 py-1 font-semibold text-white transition hover:bg-[#B91C1C]"
            >
              {resetting ? 'Đang reset…' : 'Xác nhận'}
            </button>
            <button
              type="button"
              onClick={() => setResetConfirm(false)}
              className="rounded-lg bg-white px-2 py-1 font-semibold text-[#728582]"
            >
              Hủy
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
