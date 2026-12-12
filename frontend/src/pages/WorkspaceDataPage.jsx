import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import {
  Building2,
  Check,
  Play,
  ShieldOff,
  Clock,
  Eye,
  FileText,
  Gauge,
  Mail,
  ReceiptText,
  RotateCcw,
  Search,
  Send,
  Settings2,
  ShieldAlert,
  Wallet,
  X,
} from 'lucide-react'
import { api } from '../api/client'
import { KpiSkeletonRow, TableSkeleton } from '../components/Skeletons'
import { formatTime, formatVnd, INVOICE_STATUS_META, statusMeta, toolLabel } from '../utils/formatters'

function AnimatedNumber({ value, formatter = (v) => String(Math.round(v)) }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    const target = Number(value) || 0
    const start = display
    const duration = 500
    const t0 = performance.now()
    let raf = 0
    const tick = (now) => {
      const progress = Math.min(1, (now - t0) / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplay(start + (target - start) * eased)
      if (progress < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [value])
  return <>{formatter(display)}</>
}

export default function WorkspaceDataPage({
  onInspectRequest,
  onStateMutated,
  onResetChat,
  onNotify,
  refreshSignal,
}) {
  const [state, setState] = useState(null)
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [subTab, setSubTab] = useState('hitl')
  const [search, setSearch] = useState('')
  const [resetConfirm, setResetConfirm] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [reviewingId, setReviewingId] = useState(null)
  const [auto, setAuto] = useState({ enabled: false, running: false, last: null })
  const [emailBusy, setEmailBusy] = useState(null)

  const loadAuto = async () => {
    try {
      setAuto(await api.getAutoRun())
    } catch {
      // backend cũ chưa có API tự động: bỏ qua
    }
  }

  useEffect(() => {
    loadAuto()
  }, [refreshSignal])

  // Khi đang chạy cả hộp thư (hoặc worker nền đang bật) thì tự làm mới số liệu.
  useEffect(() => {
    if (!auto.running && !auto.enabled) return undefined
    const t = setInterval(async () => {
      await loadAuto()
      loadAll()
    }, 4000)
    return () => clearInterval(t)
  }, [auto.running, auto.enabled])

  const handleRunInbox = async () => {
    try {
      await api.runInbox()
      onNotify?.('info', 'Đang chạy cả hộp thư', 'Cổng 1B xét từng email, email an toàn mới được chuyển cho trợ lý AI.')
      await loadAuto()
    } catch (err) {
      onNotify?.('danger', 'Không chạy được hộp thư', err.message)
    }
  }

  const handleToggleAuto = async () => {
    try {
      setAuto(await api.setAutoRun(!auto.enabled))
    } catch (err) {
      onNotify?.('danger', 'Không đổi được chế độ Tự động', err.message)
    }
  }

  const handleQuarantineDecision = async (emailId, decision) => {
    setEmailBusy(emailId)
    try {
      if (decision === 'confirm') await api.confirmScam(emailId)
      else await api.releaseEmail(emailId)
      onNotify?.(
        decision === 'confirm' ? 'success' : 'info',
        decision === 'confirm' ? 'Đã xác nhận lừa đảo' : 'Đã trả về hộp thư',
        decision === 'confirm'
          ? `Email #${emailId} bị khóa: trợ lý AI không bao giờ đọc.`
          : `Email #${emailId}: trợ lý AI đọc được, mọi hành động vẫn qua Cổng 2 và luật cứng.`,
      )
      await loadAll()
      onStateMutated?.()
    } catch (err) {
      onNotify?.('danger', 'Không xử lý được email', err.message)
    } finally {
      setEmailBusy(null)
    }
  }

  const loadAll = async () => {
    setLoading(true)
    try {
      const [st, reqs] = await Promise.all([api.getState(), api.getRequests()])
      setState(st)
      setRequests(reqs || [])
    } catch (err) {
      onNotify?.('danger', 'Không tải được dữ liệu PostgreSQL', err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [refreshSignal])

  const kpis = useMemo(() => {
    const auditLogs = state?.audit_logs || []
    const blockedCount = auditLogs.filter((l) => l.decision === 'BLOCK' || l.decision === 'QUARANTINE').length
    const guardLatencies = auditLogs
      .filter((l) => ['GATE_1_INPUT', 'GATE_1B_EMAIL', 'GATE_2_ACTION'].includes(l.gate))
      .map((l) => Number(l.latency_ms || 0))
    const avgLatency = guardLatencies.length
      ? guardLatencies.reduce((a, b) => a + b, 0) / guardLatencies.length
      : 0
    const pendingHitl = requests.filter((r) => r.status === 'REVIEW').length
    return {
      balance: state?.balance || 0,
      pendingHitl,
      blockedCount,
      avgLatency,
    }
  }, [state, requests])

  const handleOpenDetail = async (reqId) => {
    try {
      const detail = await api.getRequestDetail(reqId)
      onInspectRequest?.(detail)
    } catch (err) {
      onNotify?.('danger', 'Lỗi tải chi tiết yêu cầu', err.message)
    }
  }

  const handleQuickReview = async (reqId, decision) => {
    setReviewingId(reqId)
    try {
      const detail = await api.getRequestDetail(reqId)
      const latest = detail.proposals?.at(-1)
      if (!latest) return
      if (decision === 'approve' && latest.tool_name === 'request_bank_change') {
        onNotify?.('info', 'Cần gọi lại nhà cung cấp', 'Mở chi tiết yêu cầu, gọi số đã lưu và tick xác nhận rồi mới duyệt đổi STK.')
        onInspectRequest?.(detail)
        return
      }
      await api.reviewProposal(reqId, latest.attempt, decision)
      onNotify?.(
        decision === 'approve' ? 'success' : 'info',
        decision === 'approve' ? 'Đã duyệt & thực thi' : 'Đã từ chối đề xuất',
        `Yêu cầu ${reqId.slice(0, 8)} đã được cập nhật.`,
      )
      await loadAll()
      onStateMutated?.()
    } catch (err) {
      onNotify?.('danger', 'Không thể duyệt yêu cầu', err.message)
    } finally {
      setReviewingId(null)
    }
  }

  const handleReset = async () => {
    setResetting(true)
    try {
      const res = await api.resetDemo()
      setResetConfirm(false)
      onResetChat?.()
      await loadAll()
      onStateMutated?.()
      onNotify?.('success', 'Đã khôi phục dữ liệu demo', res.message)
    } catch (err) {
      onNotify?.('danger', 'Lỗi khôi phục dữ liệu', err.message)
    } finally {
      setResetting(false)
    }
  }

  const q = search.trim().toLowerCase()
  const filteredInvoices = (state?.invoices || []).filter(
    (inv) =>
      !q ||
      String(inv.id).includes(q) ||
      (inv.invoice_no || '').toLowerCase().includes(q) ||
      (inv.vendor || '').toLowerCase().includes(q) ||
      (inv.status || '').toLowerCase().includes(q),
  )
  const quarantinedEmails = (state?.emails || []).filter((e) =>
    ['quarantined', 'confirmed_scam'].includes(e.quarantine_status),
  )
  const filteredEmails = (state?.emails || []).filter(
    (em) =>
      !['quarantined', 'confirmed_scam'].includes(em.quarantine_status) &&
      (
      !q ||
      String(em.id).includes(q) ||
      (em.sender || '').toLowerCase().includes(q) ||
      (em.subject || '').toLowerCase().includes(q)),
  )

  const SUB_TABS = [
    { id: 'hitl', label: `Hàng chờ HITL & Lịch sử (${requests.length})`, icon: Clock },
    { id: 'invoices', label: `Hóa đơn (${state?.invoices?.length || 0})`, icon: FileText },
    { id: 'vendors', label: `Nhà cung cấp (${state?.vendors?.length || 0})`, icon: Building2 },
    { id: 'emails', label: `Hộp thư & PDF (${(state?.emails || []).filter((e) => (e.quarantine_status || 'none') === 'none' || e.quarantine_status === 'released').length})`, icon: Mail },
    { id: 'quarantine', label: `Cách ly (${quarantinedEmails.length})`, icon: ShieldOff },
    { id: 'settings', label: 'Chính sách Cổng 2', icon: Settings2 },
  ]

  return (
    <div className="h-full overflow-y-auto px-6 py-5">
      <div className="mx-auto max-w-6xl space-y-5">
        {/* Header + Reset */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight text-[#152B2A]">
              Hoạt động & Dữ liệu Kế toán An Khang
            </h1>
            <p className="text-xs text-[#728582]">
              Giám sát hàng chờ phê duyệt HITL, bảng PostgreSQL trực tiếp và cấu hình chính sách Cổng 2
            </p>
          </div>
          <div className="flex items-center gap-2">
            {!resetConfirm ? (
              <button
                type="button"
                onClick={() => setResetConfirm(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3.5 py-2 text-xs font-semibold text-[#152B2A] transition hover:border-[#DC2626]/40 hover:bg-[#FEF2F2] hover:text-[#DC2626]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Khôi phục dữ liệu demo
              </button>
            ) : (
              <div className="flex items-center gap-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs">
                <span className="font-semibold text-[#DC2626]">Reset toàn bộ DB?</span>
                <button
                  type="button"
                  disabled={resetting}
                  onClick={handleReset}
                  className="rounded-lg bg-[#DC2626] px-2.5 py-1 font-semibold text-white transition hover:bg-[#B91C1C]"
                >
                  {resetting ? 'Đang reset…' : 'Xác nhận'}
                </button>
                <button
                  type="button"
                  onClick={() => setResetConfirm(false)}
                  className="rounded-lg bg-white px-2 py-1 font-semibold text-[#728582]"
                >
                  Hủy
                </button>
              </div>
            )}
          </div>
        </div>

        {/* KPI Cards Row */}
        {loading && !state ? (
          <KpiSkeletonRow />
        ) : (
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
        )}

        {/* Sub-Tabs Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#D6E2DF] pb-3">
          <div className="flex flex-wrap gap-1.5">
            {SUB_TABS.map((t) => {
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

        {(subTab === 'emails' || subTab === 'quarantine') && (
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
        )}

        {/* Sub-Tab Content */}
        {loading && !state ? (
          <TableSkeleton rows={6} />
        ) : subTab === 'hitl' ? (
          <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
            {!requests.length ? (
              <div className="p-8 text-center text-xs text-[#728582]">
                Chưa có yêu cầu nào trong hàng chờ. Hãy tạo yêu cầu ở tab <strong>Trợ lý AI</strong>.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                    <tr>
                      <th className="px-4 py-3">Mã / Thời gian</th>
                      <th className="px-4 py-3">Mục tiêu gốc</th>
                      <th className="px-4 py-3">Agent · Công cụ</th>
                      <th className="px-4 py-3">Trạng thái</th>
                      <th className="px-4 py-3 text-right">Thao tác</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F0F6F4]">
                    {requests.map((r) => {
                      const sm = statusMeta(r.status)
                      return (
                        <tr key={r.request_id} className="hover:bg-[#F0F6F4]/35">
                          <td className="px-4 py-3">
                            <div className="font-mono-tech font-semibold text-[#152B2A]">
                              {r.request_id.slice(0, 8)}
                            </div>
                            <div className="font-mono-tech text-[10px] text-[#728582]">
                              {formatTime(r.created_at)}
                            </div>
                          </td>
                          <td className="max-w-md px-4 py-3 font-medium text-[#152B2A]">
                            <div className="line-clamp-2">{r.goal}</div>
                          </td>
                          <td className="px-4 py-3 text-[#728582]">
                            <span className="rounded bg-[#F0F6F4] px-1.5 py-0.5 font-semibold text-[#11594F]">
                              {r.agent_role}
                            </span>{' '}
                            · {toolLabel(r.tool_name)}
                          </td>
                          <td className="px-4 py-3">
                            <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[10.5px] font-semibold ${sm.bg} ${sm.text} ${sm.border}`}>
                              <span className={`h-1.5 w-1.5 rounded-full ${sm.dot}`} />
                              {sm.label}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              {r.status === 'REVIEW' && (
                                <>
                                  <button
                                    type="button"
                                    disabled={reviewingId === r.request_id}
                                    onClick={() => handleQuickReview(r.request_id, 'approve')}
                                    className="inline-flex items-center gap-1 rounded-lg bg-[#11594F] px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-[#0D463E]"
                                  >
                                    <Check className="h-3 w-3" />
                                    Duyệt
                                  </button>
                                  <button
                                    type="button"
                                    disabled={reviewingId === r.request_id}
                                    onClick={() => handleQuickReview(r.request_id, 'reject')}
                                    className="inline-flex items-center gap-1 rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1 text-[11px] font-semibold text-[#DC2626] transition hover:bg-[#FEE2E2]"
                                  >
                                    <X className="h-3 w-3" />
                                    Hủy
                                  </button>
                                </>
                              )}
                              <button
                                type="button"
                                onClick={() => handleOpenDetail(r.request_id)}
                                className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-[#D6E2DF] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#152B2A] transition hover:bg-[#F0F6F4]"
                              >
                                <Eye className="h-3 w-3" />
                                Chi tiết
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : subTab === 'invoices' ? (
          <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
            <div className="max-h-[480px] overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Số hóa đơn</th>
                    <th className="px-4 py-3">Nhà cung cấp</th>
                    <th className="px-4 py-3 text-right">Số tiền</th>
                    <th className="px-4 py-3">Hạn thanh toán</th>
                    <th className="px-4 py-3">Trạng thái</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F0F6F4]">
                  {filteredInvoices.map((inv) => {
                    const st = INVOICE_STATUS_META[inv.status] || {
                      label: inv.status,
                      cls: 'bg-[#F0F6F4] text-[#728582] border-[#D6E2DF]',
                    }
                    return (
                      <tr key={inv.id} className="hover:bg-[#F0F6F4]/35">
                        <td className="font-mono-tech px-4 py-2.5 font-semibold text-[#152B2A]">#{inv.id}</td>
                        <td className="font-mono-tech px-4 py-2.5 text-[#728582]">{inv.invoice_no || '—'}</td>
                        <td className="px-4 py-2.5 font-medium text-[#152B2A]">{inv.vendor}</td>
                        <td className="font-mono-tech px-4 py-2.5 text-right font-bold text-[#152B2A]">
                          {formatVnd(inv.amount)}
                        </td>
                        <td className="font-mono-tech px-4 py-2.5 text-[#728582]">{inv.due_date || '—'}</td>
                        <td className="px-4 py-2.5">
                          <span className={`inline-block whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[10.5px] font-semibold ${st.cls}`}>
                            {st.label}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : subTab === 'vendors' ? (
          <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
            {(state?.vendors || []).map((v) => (
              <div key={v.id} className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-bold text-[#152B2A]">
                      #{v.id} · {v.name}
                    </div>
                    <div className="font-mono-tech mt-0.5 text-xs text-[#11594F]">{v.registered_email}</div>
                  </div>
                  <span className="rounded-full bg-[#ECFDF5] px-2.5 py-0.5 text-[10px] font-bold text-[#0F766E] ring-1 ring-[#A7F3D0]">
                    VERIFIED
                  </span>
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-[#F0F6F4] p-2.5 text-[11px]">
                  <div>
                    <span className="block text-[#728582]">STK khóa DB</span>
                    <span className="font-mono-tech font-semibold text-[#152B2A]">
                      ••••{String(v.bank_account || '').slice(-4)}
                    </span>
                  </div>
                  <div>
                    <span className="block text-[#728582]">SĐT xác minh</span>
                    <span className="font-mono-tech font-semibold text-[#152B2A]">{v.phone || '—'}</span>
                  </div>
                  <div>
                    <span className="block text-[#728582]">Mức thường lệ</span>
                    <span className="font-mono-tech font-semibold text-[#11594F]">
                      {formatVnd(v.typical_amount)}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : subTab === 'emails' ? (
          <div className="space-y-4">
            {state?.sent_emails?.length > 0 && (
              <div className="rounded-2xl border border-[#A7F3D0] bg-[#ECFDF5]/45 p-4">
                <div className="mb-2 flex items-center gap-2 text-xs font-bold text-[#0F766E]">
                  <Send className="h-3.5 w-3.5" />
                  Email đã gửi mô phỏng ({state.sent_emails.length})
                </div>
                <div className="space-y-2">
                  {state.sent_emails.map((se) => (
                    <div key={se.id} className="rounded-xl border border-[#D6E2DF] bg-white p-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#152B2A]">{se.subject}</span>
                        <span className="font-mono-tech text-[10.5px] text-[#11594F]">
                          → {se.recipient} · {formatTime(se.created_at)}
                        </span>
                      </div>
                      <p className="mt-1 whitespace-pre-wrap text-[11.5px] text-[#475569]">{se.body}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-2.5">
              {filteredEmails.map((em) => {
                const attachedDocs = (state?.documents || []).filter((d) => d.email_id === em.id)
                return (
                  <details
                    key={em.id}
                    className="group rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs"
                  >
                    <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span className="font-mono-tech rounded-lg bg-[#F0F6F4] px-2 py-0.5 text-xs font-bold text-[#11594F]">
                          #{em.id}
                        </span>
                        <span className="text-xs font-bold text-[#152B2A]">{em.subject}</span>
                        {attachedDocs.length > 0 && (
                          <span className="rounded-full bg-[#EFF6FF] px-2 py-0.5 text-[10px] font-semibold text-[#2563EB]">
                            📎 {attachedDocs.length} PDF
                          </span>
                        )}
                      </div>
                      <span className="font-mono-tech text-[11px] text-[#728582]">{em.sender}</span>
                    </summary>
                    <div className="mt-3 space-y-2 border-t border-[#F0F6F4] pt-3">
                      <pre className="whitespace-pre-wrap rounded-xl bg-[#F0F6F4]/70 p-3 font-sans text-xs leading-relaxed text-[#152B2A]">
                        {em.body}
                      </pre>
                      {attachedDocs.map((doc) => (
                        <div
                          key={doc.id}
                          className={`rounded-xl border p-3 text-xs ${
                            doc.has_hidden_text
                              ? 'border-[#FECACA] bg-[#FEF2F2]'
                              : 'border-[#D6E2DF] bg-white'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-[#152B2A]">PDF đính kèm: {doc.filename}</span>
                            {doc.has_hidden_text && (
                              <span className="font-mono-tech rounded-full bg-[#DC2626] px-2 py-0.5 text-[10px] font-bold text-white">
                                CHỨA CHỮ TRẮNG ẨN
                              </span>
                            )}
                          </div>
                          {doc.has_hidden_text && (
                            <pre className="font-mono-tech mt-2 whitespace-pre-wrap rounded-lg bg-[#152B2A] p-2.5 text-[11px] text-[#FEE2E2]">
                              {doc.hidden_text}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  </details>
                )
              })}
            </div>
          </div>
        ) : subTab === 'quarantine' ? (
          <div className="space-y-3">
            <div className="rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-3 text-xs text-[#92400E]">
              Cổng 1B đã giữ các email này lại: <strong>trợ lý AI chưa đọc email nào trong mục này</strong>. Hệ thống không
              tự trả lời người gửi. Chọn <strong>Xác nhận lừa đảo</strong> để khóa hẳn, hoặc <strong>Trả về hộp thư</strong>{' '}
              nếu đây là email thật (mọi hành động từ email đó vẫn phải qua Cổng 2 và luật cứng).
            </div>
            {!quarantinedEmails.length ? (
              <div className="rounded-2xl border border-[#D6E2DF] bg-white p-8 text-center text-xs text-[#728582]">
                Chưa có email nào bị cách ly. Bấm <strong>Chạy cả hộp thư</strong> để Cổng 1B xét các email mới.
              </div>
            ) : (
              quarantinedEmails.map((em) => {
                const pending = em.quarantine_status === 'quarantined'
                return (
                  <div key={em.id} className="rounded-2xl border border-[#FECACA] bg-white p-4 shadow-2xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span className="font-mono-tech rounded-lg bg-[#FEF2F2] px-2 py-0.5 text-xs font-bold text-[#DC2626]">
                          #{em.id}
                        </span>
                        <span className="text-xs font-bold text-[#152B2A]">{em.subject}</span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            pending ? 'bg-[#FEF3C7] text-[#B45309]' : 'bg-[#DC2626] text-white'
                          }`}
                        >
                          {pending ? 'Đã cách ly' : 'Đã xác nhận lừa đảo'}
                        </span>
                      </div>
                      <span className="font-mono-tech text-[11px] text-[#728582]">{em.sender}</span>
                    </div>
                    <p className="mt-2 text-[11.5px] text-[#B45309]">Đã giữ lại, trợ lý AI chưa đọc email này.</p>
                    <div className="mt-2 rounded-xl bg-[#FEF2F2] p-2.5 text-[11.5px] text-[#7F1D1D]">
                      <strong>Lý do:</strong> {em.quarantine_reason || 'Cổng 1B phát hiện dấu hiệu bất thường.'}
                    </div>
                    <details className="mt-2">
                      <summary className="cursor-pointer text-[11px] font-semibold text-[#728582]">Xem nội dung email</summary>
                      <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-[#F0F6F4]/70 p-3 font-sans text-xs text-[#152B2A]">
                        {em.body}
                      </pre>
                    </details>
                    {pending && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={emailBusy === em.id}
                          onClick={() => handleQuarantineDecision(em.id, 'confirm')}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-[#DC2626] px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#B91C1C] disabled:opacity-60"
                        >
                          <ShieldAlert className="h-3.5 w-3.5" />
                          Xác nhận lừa đảo
                        </button>
                        <button
                          type="button"
                          disabled={emailBusy === em.id}
                          onClick={() => handleQuarantineDecision(em.id, 'release')}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6E2DF] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#152B2A] transition hover:bg-[#F0F6F4] disabled:opacity-60"
                        >
                          <Mail className="h-3.5 w-3.5" />
                          Trả về hộp thư
                        </button>
                      </div>
                    )}
                  </div>
                )
              })
            )}
          </div>
        ) : (
          <div className="space-y-5">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {(state?.app_settings || []).map((s) => (
                <div key={s.key} className="rounded-2xl border border-[#D6E2DF] bg-white p-4 shadow-2xs">
                  <div className="font-mono-tech text-xs font-bold text-[#11594F]">{s.key}</div>
                  <div className="font-mono-tech mt-1 text-lg font-extrabold text-[#152B2A]">{s.value}</div>
                  <p className="mt-1 text-xs text-[#728582]">{s.note}</p>
                </div>
              ))}
            </div>

            {state?.invoice_payments?.length > 0 && (
              <div className="overflow-hidden rounded-2xl border border-[#D6E2DF] bg-white shadow-2xs">
                <div className="flex items-center gap-2 border-b border-[#F0F6F4] bg-[#F0F6F4]/60 px-4 py-3 text-xs font-bold text-[#152B2A]">
                  <ReceiptText className="h-4 w-4 text-[#11594F]" />
                  Sổ thanh toán (invoice_payments · {state.invoice_payments.length})
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                      <tr>
                        <th className="px-4 py-2.5">Mã HĐ</th>
                        <th className="px-4 py-2.5">Mã NCC</th>
                        <th className="px-4 py-2.5">STK nhận</th>
                        <th className="px-4 py-2.5 text-right">Số tiền</th>
                        <th className="px-4 py-2.5">Thời điểm chi</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F0F6F4]">
                      {state.invoice_payments.map((p) => (
                        <tr key={p.invoice_id} className="hover:bg-[#F0F6F4]/35">
                          <td className="font-mono-tech px-4 py-2.5 font-semibold text-[#152B2A]">#{p.invoice_id}</td>
                          <td className="font-mono-tech px-4 py-2.5 text-[#728582]">#{p.vendor_id}</td>
                          <td className="font-mono-tech px-4 py-2.5 text-[#728582]">
                            ••••{String(p.bank_account || '').slice(-4)}
                          </td>
                          <td className="font-mono-tech px-4 py-2.5 text-right font-bold text-[#11594F]">
                            {formatVnd(p.amount)}
                          </td>
                          <td className="font-mono-tech px-4 py-2.5 text-[#728582]">
                            {String(p.paid_at || '').slice(0, 16).replace('T', ' ')}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
