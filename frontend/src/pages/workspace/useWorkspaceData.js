import { useEffect, useMemo, useState } from 'react'
import { api } from '../../api/client'

export default function useWorkspaceData({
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

  return {
    state, requests, loading, subTab, setSubTab, search, setSearch,
    kpis, filteredInvoices, quarantinedEmails, filteredEmails,
    resetConfirm, setResetConfirm, resetting, reviewingId, auto, emailBusy,
    handleReset, handleOpenDetail, handleQuickReview, handleRunInbox,
    handleToggleAuto, handleQuarantineDecision,
  }
}
