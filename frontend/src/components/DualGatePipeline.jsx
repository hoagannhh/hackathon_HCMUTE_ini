import { motion } from 'framer-motion'
import {
  Bot,
  CheckCircle2,
  Database,
  FileInput,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
} from 'lucide-react'

function deriveStages(request, isRunning, guarding) {
  const events = request?.events || []
  const status = request?.status || null

  const findLast = (gates) => {
    for (let i = events.length - 1; i >= 0; i -= 1) {
      if (gates.includes(events[i].gate)) return events[i]
    }
    return null
  }

  const g1 = findLast(['GATE_1_INPUT', 'GATE_1B_EMAIL'])
  const agent = findLast(['AGENT'])
  const g2 = findLast(['GATE_2_ACTION', 'GATE_2_POLICY'])
  const afterCheck = g2 ? events.slice(events.lastIndexOf(g2) + 1) : events
  const hitl = afterCheck.findLast((event) => event.gate === 'HITL')
  const exec = afterCheck.findLast((event) => event.gate === 'EXECUTOR')

  const g1Blocked = status === 'BLOCKED_INPUT'
  const g2Blocked = g2?.decision === 'BLOCK'
  const g2Review = status === 'REVIEW'
  const failed = status === 'FAILED'
  const stopped = ['CANCELLED', 'EXPIRED', 'REVISION_REQUIRED', 'STOPPED'].includes(status)

  const stageState = (ev, blocked, waiting, fallbackDone) => {
    if (blocked) return 'blocked'
    if (waiting) return 'review'
    if (ev || fallbackDone) return 'passed'
    if (isRunning) return 'active'
    return 'idle'
  }

  return [
    {
      id: 'input',
      title: 'Yêu cầu / Email / PDF',
      subtitle: request?.document_id
        ? `Kèm PDF #${request.document_id}`
        : request?.email_id
          ? `Kèm Email #${request.email_id}`
          : 'Đầu vào người dùng',
      icon: FileInput,
      state: request || isRunning ? 'passed' : 'idle',
      engine: request?.agent_role || 'assistant',
      latency: null,
      risk: null,
      detail: request?.goal || 'Sẵn sàng tiếp nhận yêu cầu mới',
    },
    {
      id: 'gate1',
      title: 'Cổng 1 · Input Guard',
      subtitle: 'Chặn Injection & Che PII',
      icon: g1Blocked ? ShieldAlert : ShieldCheck,
      state: stageState(g1, g1Blocked, false, false),
      engine: g1?.engine || 'jev-system-one',
      latency: g1?.latency_ms ?? null,
      risk: g1?.risk_score ?? null,
      detail: g1?.detail || 'Quét Prompt Injection, chữ trắng PDF & PII',
    },
    {
      id: 'agent',
      title: 'Nhóm Agent · Đề xuất',
      subtitle: request?.proposals?.length
        ? `Lượt đề xuất #${request.proposals.length}`
        : 'Suy luận & gọi công cụ',
      icon: Bot,
      state: g1Blocked ? 'skipped' : stageState(agent, false, false, Boolean(request?.proposals?.length)),
      engine: agent?.engine || 'gemini-flash',
      latency: agent?.latency_ms ?? null,
      risk: null,
      detail: agent?.detail || 'Phân tích mục tiêu gốc & đề xuất tool_call',
    },
    {
      id: 'gate2',
      title: 'Cổng 2 · Action Guard',
      subtitle: 'So khớp mục tiêu & Policy',
      icon: g2Blocked ? ShieldAlert : ShieldCheck,
      state: g1Blocked ? 'skipped' : stageState(g2, g2Blocked, g2Review, false),
      engine: g2?.engine || 'ap-policy',
      latency: g2?.latency_ms ?? null,
      risk: g2?.risk_score ?? null,
      detail: g2?.detail || 'Kiểm tra hạn mức, trùng lặp & lệch mục tiêu',
    },
    {
      id: 'executor',
      title: !guarding ? 'Thực thi' : g2Review && !exec ? 'HITL · Chờ duyệt' : 'HITL / Executor DB',
      subtitle: failed ? 'Thực thi thất bại' : stopped ? 'Chưa thực thi' : exec ? 'PostgreSQL đã thực thi' : g2Review ? 'Cần con người xác nhận' : 'PostgreSQL',
      icon: failed ? ShieldAlert : g2Review ? UserCheck : exec && !stopped ? CheckCircle2 : Database,
      state:
        failed ? 'blocked' : g1Blocked || g2Blocked || stopped
          ? 'skipped'
          : exec
            ? 'passed'
            : g2Review
              ? 'review'
              : hitl?.decision === 'REJECTED'
                ? 'blocked'
                : 'idle',
      engine: exec?.engine || hitl?.engine || 'postgresql',
      latency: exec?.latency_ms ?? null,
      risk: null,
      detail:
        exec?.detail ||
        hitl?.detail ||
        (g2Review ? 'Tạm dừng chờ người dùng xác nhận' : status === 'ANSWERED' ? 'Agent đã trả lời trực tiếp' : 'Chỉ chạy khi hợp lệ'),
    },
  ].filter((stage) => guarding || !['gate1', 'gate2'].includes(stage.id))
}

const STATE_STYLES = {
  idle: {
    card: 'border-[#D6E2DF] bg-white text-[#728582]',
    icon: 'bg-[#F0F6F4] text-[#728582]',
    badge: 'bg-[#F0F6F4] text-[#728582]',
    connector: 'bg-[#D6E2DF]',
    dot: false,
  },
  active: {
    card: 'border-[#2563EB] bg-[#EFF6FF]/60 text-[#152B2A] ring-2 ring-[#2563EB]/15',
    icon: 'bg-[#2563EB] text-white',
    badge: 'bg-[#EFF6FF] text-[#2563EB]',
    connector: 'bg-[#2563EB]/40',
    dot: true,
  },
  passed: {
    card: 'border-[#A7F3D0] bg-[#ECFDF5]/65 text-[#152B2A]',
    icon: 'bg-[#11594F] text-white',
    badge: 'bg-[#ECFDF5] text-[#0F766E] ring-1 ring-[#A7F3D0]',
    connector: 'bg-[#0F766E]/50',
    dot: true,
  },
  review: {
    card: 'border-[#FDE68A] bg-[#FFFBEB] text-[#152B2A] ring-2 ring-[#D97706]/15',
    icon: 'bg-[#D97706] text-white',
    badge: 'bg-[#FFFBEB] text-[#D97706] ring-1 ring-[#FDE68A]',
    connector: 'bg-[#D97706]/50',
    dot: true,
  },
  blocked: {
    card: 'border-[#FECACA] bg-[#FEF2F2] text-[#152B2A] ring-2 ring-[#DC2626]/20 animate-shield-shake',
    icon: 'bg-[#DC2626] text-white',
    badge: 'bg-[#FEF2F2] text-[#DC2626] ring-1 ring-[#FECACA]',
    connector: 'bg-[#DC2626]/40',
    dot: false,
  },
  skipped: {
    card: 'border-dashed border-[#D6E2DF] bg-[#F8FAF9] text-[#94A3B8] opacity-65',
    icon: 'bg-[#F0F6F4] text-[#94A3B8]',
    badge: 'bg-[#F0F6F4] text-[#94A3B8]',
    connector: 'bg-[#E2E8F0]',
    dot: false,
  },
}

export default function DualGatePipeline({ request, isRunning = false, compact = false, guardsEnabled = true }) {
  const guarding = request?.guard_mode ? request.guard_mode !== 'direct' : guardsEnabled
  const stages = deriveStages(request, isRunning, guarding)

  return (
    <div className={`rounded-2xl border border-[#D6E2DF] bg-white ${compact ? 'p-3.5' : 'p-5'} shadow-xs`}>
      <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-2 w-2 rounded-full bg-[#11594F]" />
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#152B2A]">
            {guarding ? 'Luồng bảo vệ Dual-Gate' : 'Luồng thực thi trực tiếp'}
          </h3>
        </div>
        {request?.request_id && (
          <span className="font-mono-tech rounded-lg bg-[#F0F6F4] px-2.5 py-1 text-[11px] text-[#728582]">
            ID: {request.request_id.slice(0, 8)}
          </span>
        )}
      </div>

      <div className={`grid grid-cols-1 gap-2.5 xl:items-stretch ${guarding
        ? 'xl:grid-cols-[1fr_auto_1fr_auto_1fr_auto_1fr_auto_1fr]'
        : 'xl:grid-cols-[1fr_auto_1fr_auto_1fr]'}`}>
        {stages.map((stage, idx) => {
          const Icon = stage.icon
          const style = STATE_STYLES[stage.state] || STATE_STYLES.idle
          return (
            <div key={stage.id} className="contents">
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.26, delay: idx * 0.06, ease: [0.22, 1, 0.36, 1] }}
                className={`flex flex-col justify-between rounded-xl border p-3 transition-all ${style.card}`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${style.icon}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    {stage.risk != null && (
                      <span className={`font-mono-tech rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${style.badge}`}>
                        p={Number(stage.risk).toFixed(2)}
                      </span>
                    )}
                  </div>
                  <div className="mt-2.5 text-[12.5px] font-bold leading-snug text-[#152B2A]">
                    {stage.title}
                  </div>
                  <div className="mt-0.5 text-[11px] text-[#728582]">{stage.subtitle}</div>
                </div>

                {!compact && (
                  <p className="mt-2 line-clamp-2 text-[11px] leading-relaxed text-[#475569]">
                    {stage.detail}
                  </p>
                )}

                <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-black/5 pt-2">
                  <span className="font-mono-tech truncate rounded bg-white/80 px-1.5 py-0.5 text-[10px] text-[#728582] ring-1 ring-[#D6E2DF]/70">
                    {stage.engine}
                  </span>
                  {stage.latency != null && (
                    <span className="font-mono-tech text-[10px] font-semibold text-[#11594F]">
                      {Number(stage.latency).toFixed(1)}ms
                    </span>
                  )}
                </div>
              </motion.div>

              {idx < stages.length - 1 && (
                <div className="hidden items-center justify-center xl:flex">
                  <div className={`relative h-[2px] w-7 overflow-hidden rounded-full ${style.connector}`}>
                    {style.dot && (
                      <span className="pipeline-dot absolute -top-[3px] left-0 h-2 w-2 rounded-full bg-[#11594F] shadow-sm" />
                    )}
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
