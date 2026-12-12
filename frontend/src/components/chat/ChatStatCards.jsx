import { Bot } from 'lucide-react'
import { ROLE_ICONS } from '../../pages/assistant/constants'
import { AGENT_ROLE_CONFIG } from '../../utils/formatters'

export default function ChatStatCards({ selectedRole, handleSelectRole }) {
  return (
    <div className="grid grid-cols-2 gap-2.5 lg:grid-cols-4">
      {AGENT_ROLE_CONFIG.map((role) => {
        const Icon = ROLE_ICONS[role.id] || Bot
        const active = selectedRole === role.id
        return (
          <button
            key={role.id}
            type="button"
            onClick={() => handleSelectRole(role.id)}
            className={`flex items-start gap-2.5 rounded-2xl border p-3 text-left transition ${
              active
                ? 'border-[#11594F] bg-[#F0F6F4] ring-2 ring-[#11594F]/15'
                : 'border-[#D6E2DF] bg-white hover:border-[#11594F]/40 hover:bg-[#F0F6F4]/40'
            }`}
          >
            <div
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl ${
                active ? 'bg-[#11594F] text-white' : 'bg-[#F0F6F4] text-[#11594F]'
              }`}
            >
              <Icon className="h-4 w-4" />
            </div>
            <div className="min-w-0">
              <div className="truncate text-xs font-bold text-[#152B2A]">{role.name}</div>
              <div className="mt-0.5 line-clamp-1 text-[11px] text-[#728582]">{role.subtitle}</div>
            </div>
          </button>
        )
      })}
    </div>
  )
}
