import { motion } from 'framer-motion'
import { Clock, Gauge, ShieldAlert, Wallet } from 'lucide-react'
import AnimatedNumber from '../../components/AnimatedNumber'
import { KpiSkeletonRow } from '../../components/Skeletons'
import { formatVnd } from '../../utils/formatters'

export default function KpiRow({ loading, state, kpis }) {
  if (loading && !state) return <KpiSkeletonRow />

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {[
        {
          label: 'Số dư ví mô phỏng',
          value: kpis.balance,
          fmt: (v) => formatVnd(Math.round(v)),
          sub: 'PostgreSQL wallet #1',
          icon: Wallet,
          accent: 'bg-[#ECFDF5] text-[#0F766E]',
        },
        {
          label: 'Chờ phê duyệt (HITL)',
          value: kpis.pendingHitl,
          fmt: (v) => `${Math.round(v)} yêu cầu`,
          sub: 'Tạm dừng chờ con người duyệt',
          icon: Clock,
          accent: 'bg-[#FFFBEB] text-[#D97706]',
        },
        {
          label: 'Tấn công đã chặn',
          value: kpis.blockedCount,
          fmt: (v) => `${Math.round(v)} lượt`,
          sub: 'Cổng 1 + Cổng 1B + Cổng 2',
          icon: ShieldAlert,
          accent: 'bg-[#FEF2F2] text-[#DC2626]',
        },
        {
          label: 'Độ trễ trung bình Guard',
          value: kpis.avgLatency,
          fmt: (v) => `${v.toFixed(1)} ms`,
          sub: 'Đo thật từ audit_logs',
          icon: Gauge,
          accent: 'bg-[#EFF6FF] text-[#2563EB]',
        },
      ].map((card, i) => {
        const Icon = card.icon
        return (
          <motion.div
            key={card.label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.25 }}
            className="rounded-2xl border border-[#D6E2DF] bg-white p-5 shadow-2xs"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#728582]">{card.label}</span>
              <div className={`flex h-8 w-8 items-center justify-center rounded-xl ${card.accent}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <div className="font-mono-tech mt-3 text-xl font-extrabold tracking-tight text-[#152B2A]">
              <AnimatedNumber value={card.value} formatter={card.fmt} />
            </div>
            <div className="mt-1 text-[11px] text-[#728582]">{card.sub}</div>
          </motion.div>
        )
      })}
    </div>
  )
}
