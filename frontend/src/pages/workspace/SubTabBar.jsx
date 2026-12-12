import { Play, Search } from 'lucide-react'

export default function SubTabBar({ tabs, subTab, setSubTab, search, setSearch }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#D6E2DF] pb-3">
      <div className="flex flex-wrap gap-1.5">
        {tabs.map((t) => {
          const Icon = t.icon
          const active = subTab === t.id
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => {
                setSubTab(t.id)
                setSearch('')
              }}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                active
                  ? 'bg-[#11594F] text-white shadow-xs'
                  : 'bg-[#F0F6F4]/70 text-[#152B2A] hover:bg-[#F0F6F4]'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          )
        })}
      </div>

      {(subTab === 'invoices' || subTab === 'emails') && (
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#728582]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm nhanh…"
            className="w-56 rounded-xl border border-[#D6E2DF] bg-white py-1.5 pl-8 pr-3 text-xs text-[#152B2A] focus:border-[#11594F] focus:outline-none"
          />
        </div>
      )}
    </div>
  )
}

export function InboxControls({ auto, handleRunInbox, handleToggleAuto }) {
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-[#D6E2DF] bg-white px-4 py-2.5 text-xs">
      <button
        type="button"
        disabled={auto.running}
        onClick={handleRunInbox}
        className="inline-flex items-center gap-1.5 rounded-xl bg-[#11594F] px-3.5 py-1.5 font-semibold text-white transition hover:bg-[#0D463E] disabled:opacity-60"
      >
        <Play className="h-3.5 w-3.5" />
        {auto.running ? 'Đang chạy hộp thư…' : 'Chạy cả hộp thư'}
      </button>
      <label className="inline-flex cursor-pointer items-center gap-2 text-[#152B2A]">
        <input type="checkbox" checked={auto.enabled} onChange={handleToggleAuto} className="h-3.5 w-3.5 accent-[#11594F]" />
        Tự động xử lý khi có email mới
      </label>
      {auto.last && (
        <span className="text-[#728582]">
          Lần chạy gần nhất: xét {auto.last.screened}, cách ly {auto.last.quarantined}, trợ lý xử lý {auto.last.agent_runs}
          {auto.last.errors ? `, lỗi ${auto.last.errors}` : ''}
        </span>
      )}
    </div>
  )
}
