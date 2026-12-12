import { blockedChecks } from '../utils/audit'
import { GATE_LABELS } from '../utils/formatters'

export default function BlockedReasons({ request, attempt, className = 'mt-2' }) {
  const blocks = blockedChecks(request, attempt)
  if (!blocks.length) return null

  return (
    <section className={`${className} text-xs text-[#991B1B]`} aria-label="Lý do bị chặn">
      <h3 className="font-bold">Lý do bị chặn</h3>
      <ul className="mt-1 space-y-1">
        {blocks.map((block, index) => (
          <li key={index} className="leading-relaxed">
            <strong>
              {GATE_LABELS[block.gate] || block.gate}{block.attempt ? ` · Lượt #${block.attempt}` : ''}
            </strong>
            {' · '}{block.detail || 'Nhật ký chưa có nội dung lý do.'}
          </li>
        ))}
      </ul>
    </section>
  )
}
