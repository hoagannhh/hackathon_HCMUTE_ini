export function KpiSkeletonRow() {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="rounded-2xl border border-[#D6E2DF] bg-white p-5">
          <div className="skeleton-mint h-3.5 w-24 rounded-md" />
          <div className="skeleton-mint mt-3 h-7 w-36 rounded-lg" />
          <div className="skeleton-mint mt-3 h-3 w-28 rounded-md" />
        </div>
      ))}
    </div>
  )
}

export function TableSkeleton({ rows = 5 }) {
  return (
    <div className="space-y-2.5 rounded-2xl border border-[#D6E2DF] bg-white p-5">
      <div className="skeleton-mint h-4 w-48 rounded-md" />
      <div className="mt-4 space-y-2">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="skeleton-mint h-10 w-full rounded-xl" />
        ))}
      </div>
    </div>
  )
}

export function ChatLoadingBubble() {
  return (
    <div className="flex items-start gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#11594F]/10 text-[#11594F]">
        <span className="h-2.5 w-2.5 rounded-full bg-[#11594F] animate-pulse" />
      </div>
      <div className="w-full max-w-md space-y-2 rounded-2xl border border-[#D6E2DF] bg-[#F0F6F4]/70 p-4">
        <div className="flex items-center gap-2 text-xs font-medium text-[#11594F]">
          <span className="inline-block h-2 w-2 rounded-full bg-[#11594F] animate-ping" />
          Đang chạy qua Cổng 1 → AI Agent → Cổng 2…
        </div>
        <div className="skeleton-mint h-3.5 w-3/4 rounded-md" />
        <div className="skeleton-mint h-3.5 w-1/2 rounded-md" />
      </div>
    </div>
  )
}
