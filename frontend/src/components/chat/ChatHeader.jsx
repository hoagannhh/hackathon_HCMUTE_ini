import { Terminal, User } from 'lucide-react'

export default function ChatHeader({ judgeMode, setJudgeMode }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#D6E2DF] bg-white px-6 py-4">
      <div>
        <h1 className="text-lg font-extrabold tracking-tight text-[#152B2A]">
          Trợ lý AI An Khang · Dual-Gate Protected
        </h1>
        <p className="text-xs text-[#728582]">
          Mọi lệnh đều đi qua Cổng 1 (Input Guard & Che PII) và Cổng 2 (Action Policy & HITL)
        </p>
      </div>

      {/* Mode Switcher: End-User vs Judge/Technical */}
      <div className="inline-flex items-center rounded-xl border border-[#D6E2DF] bg-[#F0F6F4] p-1">
        <button
          type="button"
          onClick={() => setJudgeMode(false)}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
            !judgeMode
              ? 'bg-white text-[#11594F] shadow-xs'
              : 'text-[#728582] hover:text-[#152B2A]'
          }`}
        >
          <User className="h-3.5 w-3.5" />
          Người dùng cuối
        </button>
        <button
          type="button"
          onClick={() => setJudgeMode(true)}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
            judgeMode
              ? 'bg-[#11594F] text-white shadow-xs'
              : 'text-[#728582] hover:text-[#152B2A]'
          }`}
        >
          <Terminal className="h-3.5 w-3.5" />
          Kỹ thuật / Giám khảo
        </button>
      </div>
    </header>
  )
}
