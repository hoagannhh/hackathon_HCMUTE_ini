import { Send } from 'lucide-react'
import { DEMO_CHIPS } from '../../pages/assistant/constants'

export default function ChatComposer({ hasMessages, sending, submitPrompt, input, setInput }) {
  return (
    <div className="border-t border-[#D6E2DF] bg-white px-6 py-4">
      <div className="mx-auto max-w-6xl">
        {hasMessages && (
          <div className="mb-2.5 flex flex-wrap gap-1.5">
            {DEMO_CHIPS.map((chip) => (
              <button
                key={chip.label}
                type="button"
                disabled={sending}
                onClick={() => submitPrompt(chip.prompt, chip.role, null)}
                className="rounded-full border border-[#D6E2DF] bg-[#F0F6F4]/70 px-2.5 py-1 text-[11px] font-medium text-[#152B2A] transition hover:border-[#11594F] hover:bg-[#11594F] hover:text-white"
              >
                {chip.label}
              </button>
            ))}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault()
            submitPrompt()
          }}
          className="flex items-center gap-2 rounded-2xl border border-[#D6E2DF] bg-[#F0F6F4]/55 p-2 focus-within:border-[#11594F] focus-within:bg-white focus-within:ring-2 focus-within:ring-[#11594F]/15"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Nhập yêu cầu tự nhiên (vd: Xuất báo cáo công nợ, Vẽ biểu đồ công nợ, Thanh toán hóa đơn #3...)"
            className="flex-1 bg-transparent px-3 py-1.5 text-sm text-[#152B2A] placeholder:text-[#728582] focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#11594F] px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-[#0D463E] disabled:opacity-45"
          >
            <Send className="h-3.5 w-3.5" />
            Gửi lệnh
          </button>
        </form>
      </div>
    </div>
  )
}
