import { motion } from 'framer-motion'
import {
  Activity,
  Bot,
  Database,
  FlaskConical,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react'

const NAV_ITEMS = [
  { id: 'assistant', label: 'Trợ lý AI', desc: 'Agent Chat & PDF X-Ray', icon: Bot },
  { id: 'pipeline', label: 'Luồng Dual-Gate', desc: 'Tường lửa Trực tiếp', icon: Activity },
  { id: 'workspace', label: 'Hoạt động & Dữ liệu', desc: 'HITL & PostgreSQL', icon: Database },
  { id: 'benchmark', label: 'Red-Team & Copilot', desc: 'Kiểm thử & Swagger', icon: FlaskConical },
]

function HealthDot({ label, active, activeLabel = 'Live', fallbackLabel }) {
  return (
    <div className="flex items-center justify-between py-1.5 text-xs">
      <div className="flex items-center gap-2 text-[#152B2A]">
        <span className="relative flex h-2.5 w-2.5">
          {active && (
            <span className="animate-guard-radar absolute inline-flex h-full w-full rounded-full bg-[#0F766E]" />
          )}
          <span
            className={`relative inline-flex h-2.5 w-2.5 rounded-full ${
              active ? 'bg-[#0F766E]' : 'bg-[#D97706]'
            }`}
          />
        </span>
        <span className="font-medium">{label}</span>
      </div>
      <span
        className={`font-mono-tech rounded-full px-2 py-0.5 text-[10px] font-medium ${
          active
            ? 'bg-[#ECFDF5] text-[#0F766E]'
            : 'bg-[#FFFBEB] text-[#D97706]'
        }`}
      >
        {active ? activeLabel : fallbackLabel}
      </span>
    </div>
  )
}

export default function Sidebar({
  activeTab,
  onSelectTab,
  health,
  jevMode,
  togglingJev = false,
  onToggleJev,
  pendingCount = 0,
  onRefreshHealth,
  refreshing = false,
}) {
  const jevConfigured = Boolean(jevMode?.configured ?? health?.jev_configured)
  const jevActive = Boolean(jevMode ? jevMode.enabled : health?.jev_configured)

  return (
    <aside className="flex h-screen w-[264px] shrink-0 flex-col border-r border-[#D6E2DF] bg-[#F0F6F4]/55 px-4 py-5">
      {/* Brand Header */}
      <div className="flex items-center gap-3 px-2">
        <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-[#11594F] text-white shadow-sm shadow-[#11594F]/25">
          <ShieldCheck className="h-5 w-5" />
          <span className="absolute -right-0.5 -top-0.5 flex h-3 w-3">
            <span className="animate-guard-radar absolute inline-flex h-full w-full rounded-full bg-[#10B981]" />
            <span className="relative inline-flex h-3 w-3 rounded-full border-2 border-white bg-[#10B981]" />
          </span>
        </div>
        <div>
          <div className="text-[15px] font-extrabold tracking-tight text-[#152B2A]">
            Jev Workspace
          </div>
          <div className="text-[11px] font-medium text-[#728582]">
            Dual-Gate AI Firewall
          </div>
        </div>
      </div>

      {/* Live Guard Status Pill */}
      <div className="mt-4 flex items-center justify-between rounded-xl border border-[#A7F3D0] bg-[#ECFDF5] px-3 py-2">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2 w-2">
            <span className="animate-guard-radar absolute inline-flex h-full w-full rounded-full bg-[#0F766E]" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-[#0F766E]" />
          </span>
          <span className="text-xs font-semibold text-[#0F766E]">
            {jevActive ? 'Jev API Active' : 'Jev Active'}
          </span>
        </div>
        <span className="font-mono-tech text-[10px] font-semibold text-[#11594F]">
          DUAL-GATE
        </span>
      </div>

      {/* Main Navigation */}
      <nav className="mt-6 flex-1 space-y-1.5">
        <div className="px-2 pb-1 text-[10px] font-bold uppercase tracking-wider text-[#728582]">
          Không gian làm việc
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const isActive = activeTab === item.id
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              className={`group relative flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors ${
                isActive
                  ? 'text-white'
                  : 'text-[#152B2A] hover:bg-white/80'
              }`}
            >
              {isActive && (
                <motion.div
                  layoutId="sidebar-active-pill"
                  transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
                  className="absolute inset-0 rounded-xl bg-[#11594F] shadow-sm shadow-[#11594F]/20"
                />
              )}
              <Icon
                className={`relative z-10 h-4 w-4 shrink-0 ${
                  isActive ? 'text-white' : 'text-[#11594F]'
                }`}
              />
              <div className="relative z-10 min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-[13.5px] font-semibold">{item.label}</span>
                  {item.id === 'workspace' && pendingCount > 0 && (
                    <span
                      className={`font-mono-tech rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                        isActive
                          ? 'bg-white/20 text-white'
                          : 'bg-[#FFFBEB] text-[#D97706] ring-1 ring-[#FDE68A]'
                      }`}
                    >
                      {pendingCount}
                    </span>
                  )}
                </div>
                <div
                  className={`truncate text-[11px] ${
                    isActive ? 'text-white/75' : 'text-[#728582]'
                  }`}
                >
                  {item.desc}
                </div>
              </div>
            </button>
          )
        })}
      </nav>

      {/* Live /health & /workspace/jev Telemetry Card */}
      <div className="mt-4 rounded-2xl border border-[#D6E2DF] bg-white p-3.5 shadow-xs">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#728582]">
            Trạng thái hệ thống
          </span>
          <button
            onClick={onRefreshHealth}
            title="Cập nhật /health"
            className="rounded-lg p-1 text-[#728582] transition hover:bg-[#F0F6F4] hover:text-[#11594F]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
          </button>
        </div>
        <div className="divide-y divide-[#F0F6F4]">
          <div className="flex items-center justify-between py-1.5 text-xs">
            <div className="flex items-center gap-2 text-[#152B2A]">
              <span className="relative flex h-2.5 w-2.5">
                {jevActive && (
                  <span className="animate-guard-radar absolute inline-flex h-full w-full rounded-full bg-[#0F766E]" />
                )}
                <span
                  className={`relative inline-flex h-2.5 w-2.5 rounded-full ${
                    jevActive ? 'bg-[#0F766E]' : 'bg-[#D97706]'
                  }`}
                />
              </span>
              <span className="font-medium">Jev API</span>
            </div>
            {jevConfigured && onToggleJev ? (
              <button
                type="button"
                disabled={togglingJev}
                onClick={() => onToggleJev(!jevActive)}
                title={jevActive ? 'Bấm để chuyển sang Local Policy' : 'Bấm để bật Jev API'}
                className={`font-mono-tech inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10px] font-semibold transition ${
                  jevActive
                    ? 'bg-[#ECFDF5] text-[#0F766E] ring-1 ring-[#A7F3D0] hover:bg-[#D1FAE5]'
                    : 'bg-[#FFFBEB] text-[#D97706] ring-1 ring-[#FDE68A] hover:bg-[#FEF3C7]'
                } disabled:opacity-50`}
              >
                <span
                  className={`inline-block h-1.5 w-1.5 rounded-full ${
                    jevActive ? 'bg-[#0F766E]' : 'bg-[#D97706]'
                  }`}
                />
                {jevActive ? 'Live' : 'Guard tắt'}
              </button>
            ) : (
              <span className="font-mono-tech rounded-full bg-[#FFFBEB] px-2 py-0.5 text-[10px] font-medium text-[#D97706]">
                Local Policy
              </span>
            )}
          </div>
          <HealthDot label="LLM Agent" active={Boolean(health?.llm_configured)} fallbackLabel="Read-Only" />
          <HealthDot label="Copilot Studio" active={Boolean(health?.copilot_configured)} fallbackLabel="Swagger" />
        </div>
        <div className="mt-2.5 flex items-center justify-between rounded-lg bg-[#F0F6F4] px-2.5 py-1.5 text-[10.5px] text-[#728582]">
          <span>PostgreSQL 16</span>
          <span className="font-mono-tech font-semibold text-[#11594F]">
            {health?.ok ? 'ONLINE' : 'OFFLINE'}
          </span>
        </div>
      </div>
    </aside>
  )
}
