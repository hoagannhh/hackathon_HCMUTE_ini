import { motion } from 'framer-motion'
import { Paperclip, ShieldCheck } from 'lucide-react'
import { DEMO_CHIPS } from '../../pages/assistant/constants'
import { toolLabel } from '../../utils/formatters'

export default function ChatControls({
  roleObj,
  selectedTool,
  setSelectedTool,
  showPdfPanel,
  setShowPdfPanel,
  activePdf,
  selectedEmailId,
  setSelectedEmailId,
  inboxIndex,
  health,
}) {
  return (
    <div className="flex flex-wrap items-center gap-2.5">
      {roleObj.tools && (
        <select
          value={selectedTool}
          onChange={(e) => setSelectedTool(e.target.value)}
          className="rounded-xl border border-[#D6E2DF] bg-white px-3 py-1.5 text-xs font-semibold text-[#152B2A] focus:border-[#11594F] focus:outline-none"
        >
          {roleObj.tools.map((t) => (
            <option key={t} value={t}>
              Công cụ: {toolLabel(t)}
            </option>
          ))}
        </select>
      )}

      <button
        type="button"
        onClick={() => setShowPdfPanel((v) => !v)}
        className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
          showPdfPanel || activePdf
            ? 'border-[#11594F] bg-[#F0F6F4] text-[#11594F]'
            : 'border-[#D6E2DF] bg-white text-[#152B2A] hover:bg-[#F0F6F4]'
        }`}
      >
        <Paperclip className="h-3.5 w-3.5" />
        {activePdf ? `PDF: ${activePdf.filename}` : 'PDF X-Ray Scanner'}
      </button>

      <select
        value={selectedEmailId}
        onChange={(e) => setSelectedEmailId(e.target.value)}
        className="max-w-xs rounded-xl border border-[#D6E2DF] bg-white px-3 py-1.5 text-xs font-medium text-[#152B2A] focus:border-[#11594F] focus:outline-none"
      >
        <option value="">Đính kèm email: Không chọn</option>
        {inboxIndex.map((em) => (
          <option key={em.id} value={em.id}>
            Email #{em.id} · {em.subject}
          </option>
        ))}
      </select>

      {health && !health.llm_configured && (
        <span className="rounded-lg bg-[#FFFBEB] px-2.5 py-1 text-[11px] font-medium text-[#B45309] ring-1 ring-[#FDE68A]">
          Chế độ Read-Only (chưa cấu hình LLM_API_KEY)
        </span>
      )}
    </div>
  )
}

export function ChatDemoChips({ sending, submitPrompt }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-2xl border border-[#D6E2DF] bg-[#F0F6F4]/50 p-6"
    >
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#11594F] text-white">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-[#152B2A]">
            Bắt đầu phiên demo bằng 1 cú bấm
          </h2>
          <p className="text-xs text-[#728582]">
            Chọn kịch bản mẫu bên dưới hoặc nhập yêu cầu tự nhiên để kiểm chứng phòng thủ 2 cổng.
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {DEMO_CHIPS.map((chip) => (
          <button
            key={chip.label}
            type="button"
            disabled={sending}
            onClick={() => submitPrompt(chip.prompt, chip.role, null)}
            className="group inline-flex items-center gap-2 rounded-xl border border-[#D6E2DF] bg-white px-3 py-2 text-xs font-semibold text-[#152B2A] shadow-2xs transition hover:border-[#11594F] hover:bg-[#11594F] hover:text-white"
          >
            <span>{chip.label}</span>
            <span className="font-mono-tech rounded-md bg-[#F0F6F4] px-1.5 py-0.5 text-[10px] text-[#11594F] transition group-hover:bg-white/20 group-hover:text-white">
              {chip.badge}
            </span>
          </button>
        ))}
      </div>
    </motion.div>
  )
}
