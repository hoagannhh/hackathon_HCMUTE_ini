import { motion } from 'framer-motion'
import { BarChart3, PieChart as PieIcon, TrendingUp } from 'lucide-react'
import { formatCompactVnd, formatVnd, INVOICE_STATUS_META } from '../utils/formatters'

const CHART_PALETTE = ['#11594F', '#0F766E', '#2563EB', '#D97706', '#7C3AED', '#DC2626', '#0891B2', '#4F46E5']

const METRIC_LABELS = {
  count: 'Số lượng',
  total_amount: 'Tổng tiền',
  average_amount: 'Trung bình',
}

function getGroupLabel(report) {
  if (report.group_by === 'month') {
    return report.source === 'payments' ? 'Tháng chi tiền' : 'Tháng đến hạn'
  }
  return report.group_by === 'vendor' ? 'Nhà cung cấp' : 'Trạng thái'
}

function formatCategory(report, category) {
  if (report.group_by === 'status') {
    return INVOICE_STATUS_META[category]?.label || category
  }
  return category
}

function formatMetricVal(metric, value, source) {
  if (metric === 'count') {
    return `${new Intl.NumberFormat('vi-VN').format(Number(value) || 0)} ${source === 'payments' ? 'GD' : 'HĐ'}`
  }
  return formatVnd(Math.round(Number(value) || 0))
}

function BarViz({ rows, report }) {
  const metric = report.metric || 'total_amount'
  const maxVal = Math.max(...rows.map((r) => Number(r[metric]) || 0), 1)

  return (
    <div className="space-y-2.5">
      {rows.map((row, idx) => {
        const val = Number(row[metric]) || 0
        const pct = Math.max(4, (val / maxVal) * 100)
        const label = formatCategory(report, row.category)
        const color = CHART_PALETTE[idx % CHART_PALETTE.length]
        return (
          <div key={row.category} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-semibold text-[#152B2A]" title={label}>
                {label}
              </span>
              <span className="font-mono-tech shrink-0 text-[11px] font-bold text-[#11594F]">
                {formatMetricVal(metric, val, report.source)}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#F0F6F4]">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${pct}%` }}
                transition={{ duration: 0.45, delay: idx * 0.04, ease: [0.22, 1, 0.36, 1] }}
                style={{ backgroundColor: color }}
                className="h-full rounded-full"
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

function LineViz({ rows, report }) {
  const metric = report.metric || 'total_amount'
  const w = 520
  const h = 180
  const padL = 56
  const padR = 20
  const padT = 18
  const padB = 30
  const maxVal = Math.max(...rows.map((r) => Number(r[metric]) || 0), 1)

  const points = rows.map((row, idx) => {
    const x =
      rows.length === 1
        ? padL + (w - padL - padR) / 2
        : padL + (idx / (rows.length - 1)) * (w - padL - padR)
    const val = Number(row[metric]) || 0
    const y = h - padB - (val / maxVal) * (h - padT - padB)
    return { x, y, val, label: formatCategory(report, row.category) }
  })

  const pathD = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ')
  const areaD = `${pathD} L ${points.at(-1).x} ${h - padB} L ${points[0].x} ${h - padB} Z`

  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${w} ${h}`} className="h-48 w-full min-w-[360px]">
        {[0, 0.5, 1].map((ratio) => {
          const y = h - padB - ratio * (h - padT - padB)
          const tickVal = maxVal * ratio
          return (
            <g key={ratio}>
              <line x1={padL} y1={y} x2={w - padR} y2={y} stroke="#E2EBE8" strokeDasharray="3 3" />
              <text x={padL - 8} y={y + 3} textAnchor="end" fontSize="10" fill="#728582" className="font-mono-tech">
                {metric === 'count' ? Math.round(tickVal) : formatCompactVnd(tickVal)}
              </text>
            </g>
          )
        })}
        <path d={areaD} fill="#11594F" fillOpacity="0.09" />
        <path d={pathD} fill="none" stroke="#11594F" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        {points.map((p, idx) => (
          <g key={idx}>
            <circle cx={p.x} cy={p.y} r="4.5" fill="#FFFFFF" stroke="#11594F" strokeWidth="2.5" />
            <text x={p.x} y={h - 10} textAnchor="middle" fontSize="10" fill="#728582" className="font-mono-tech">
              {p.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  )
}

function PieViz({ rows, report }) {
  const metric = report.metric || 'total_amount'
  const total = rows.reduce((acc, r) => acc + Math.max(0, Number(r[metric]) || 0), 0) || 1
  const radius = 56
  const cx = 74
  const cy = 74
  const circ = 2 * Math.PI * radius
  let cumulative = 0

  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row">
      <svg width="148" height="148" viewBox="0 0 148 148" className="shrink-0">
        {rows.map((row, idx) => {
          const val = Math.max(0, Number(row[metric]) || 0)
          const frac = val / total
          const dash = frac * circ
          const offset = -cumulative * circ
          cumulative += frac
          return (
            <circle
              key={row.category}
              cx={cx}
              cy={cy}
              r={radius}
              fill="none"
              stroke={CHART_PALETTE[idx % CHART_PALETTE.length]}
              strokeWidth="22"
              strokeDasharray={`${dash} ${circ}`}
              strokeDashoffset={offset}
              transform={`rotate(-90 ${cx} ${cy})`}
            />
          )
        })}
        <text x={cx} y={cy - 3} textAnchor="middle" fontSize="10" fill="#728582">
          Tổng
        </text>
        <text x={cx} y={cy + 12} textAnchor="middle" fontSize="11" fontWeight="700" fill="#152B2A" className="font-mono-tech">
          {metric === 'count' ? `${total}` : formatCompactVnd(total)}
        </text>
      </svg>

      <div className="w-full flex-1 space-y-2">
        {rows.map((row, idx) => {
          const val = Math.max(0, Number(row[metric]) || 0)
          const pct = ((val / total) * 100).toFixed(1)
          return (
            <div key={row.category} className="flex items-center justify-between gap-2 text-xs">
              <div className="flex min-w-0 items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: CHART_PALETTE[idx % CHART_PALETTE.length] }}
                />
                <span className="truncate font-medium text-[#152B2A]">
                  {formatCategory(report, row.category)}
                </span>
              </div>
              <span className="font-mono-tech shrink-0 text-[11px] font-semibold text-[#11594F]">
                {pct}% · {formatMetricVal(metric, val, report.source)}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function AnalyticsCard({ report }) {
  if (!report) return null
  const rows = report.rows || []
  const groupLabel = getGroupLabel(report)
  const metricLabel = METRIC_LABELS[report.metric] || 'Tổng tiền'
  const countUnit = report.source === 'payments' ? 'giao dịch' : 'hóa đơn'
  const ChartIcon = report.chart_type === 'pie' ? PieIcon : report.chart_type === 'line' ? TrendingUp : BarChart3

  return (
    <div className="space-y-2.5">
      {report.chart_type && rows.length > 0 && (
        <div className="rounded-xl border border-[#D6E2DF] bg-white p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#F0F6F4] text-[#11594F]">
                <ChartIcon className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-bold text-[#152B2A]">
                  {metricLabel} theo {groupLabel.toLowerCase()}
                </div>
                <div className="font-mono-tech text-[10.5px] text-[#728582]">
                  {new Intl.NumberFormat('vi-VN').format(report.total_count)} {countUnit} · Tổng {formatVnd(report.grand_total)}
                </div>
              </div>
            </div>
            <span className="font-mono-tech rounded-full bg-[#F0F6F4] px-2 py-0.5 text-[10px] font-semibold uppercase text-[#11594F]">
              {report.chart_type} · PostgreSQL
            </span>
          </div>

          {report.chart_type === 'pie' ? (
            <PieViz rows={rows} report={report} />
          ) : report.chart_type === 'line' ? (
            <LineViz rows={rows} report={report} />
          ) : (
            <BarViz rows={rows} report={report} />
          )}
        </div>
      )}

      {rows.length > 0 ? (
        <div className="overflow-hidden rounded-xl border border-[#D6E2DF] bg-white">
          <div className="flex items-center justify-between border-b border-[#F0F6F4] bg-[#F0F6F4]/50 px-3.5 py-2 text-[11px] text-[#728582]">
            <span className="font-semibold text-[#152B2A]">
              Thống kê theo {groupLabel.toLowerCase()}
            </span>
            <span className="font-mono-tech font-semibold text-[#11594F]">
              {new Intl.NumberFormat('vi-VN').format(report.total_count)} {countUnit} · {formatVnd(report.grand_total)}
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[480px] text-left text-xs">
              <thead className="bg-[#F0F6F4] text-[11px] font-semibold text-[#728582]">
                <tr>
                  <th className="px-3 py-2">{groupLabel}</th>
                  <th className="px-3 py-2 text-right">Số lượng</th>
                  <th className="px-3 py-2 text-right">Tổng tiền</th>
                  <th className="px-3 py-2 text-right">Trung bình</th>
                  <th className="px-3 py-2 text-right">Thấp – Cao nhất</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F0F6F4]">
                {rows.map((row) => (
                  <tr key={row.category} className="hover:bg-[#F0F6F4]/35">
                    <td className="px-3 py-2 font-medium text-[#152B2A]">
                      {formatCategory(report, row.category)}
                    </td>
                    <td className="font-mono-tech px-3 py-2 text-right text-[#152B2A]">{row.count}</td>
                    <td className="font-mono-tech px-3 py-2 text-right font-semibold text-[#11594F]">
                      {formatVnd(row.total_amount)}
                    </td>
                    <td className="font-mono-tech px-3 py-2 text-right text-[#728582]">
                      {formatVnd(Math.round(row.average_amount))}
                    </td>
                    <td className="font-mono-tech px-3 py-2 text-right text-[11px] text-[#728582]">
                      {formatCompactVnd(row.min_amount)} – {formatCompactVnd(row.max_amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-[#D6E2DF] p-3 text-xs text-[#728582]">
          Không có dữ liệu phù hợp với bộ lọc thống kê.
        </div>
      )}
    </div>
  )
}
