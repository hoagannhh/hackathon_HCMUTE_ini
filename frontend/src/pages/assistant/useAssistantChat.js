import { useEffect, useRef, useState } from 'react'
import { api } from '../../api/client'
import { AGENT_ROLE_CONFIG } from '../../utils/formatters'

export default function useAssistantChat({ messages, setMessages, onLatestRequest, onStateMutated, onNotify }) {
  const [judgeMode, setJudgeMode] = useState(false)
  const [selectedRole, setSelectedRole] = useState('assistant')
  const [selectedTool, setSelectedTool] = useState('')
  const [showPdfPanel, setShowPdfPanel] = useState(false)
  const [activePdf, setActivePdf] = useState(null)
  const [inboxIndex, setInboxIndex] = useState([])
  const [selectedEmailId, setSelectedEmailId] = useState('')
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [activePipelineReq, setActivePipelineReq] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    api.getInboxIndex().then(setInboxIndex).catch(() => {})
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const roleObj = AGENT_ROLE_CONFIG.find((r) => r.id === selectedRole) || AGENT_ROLE_CONFIG[0]

  const handleSelectRole = (roleId) => {
    setSelectedRole(roleId)
    const cfg = AGENT_ROLE_CONFIG.find((r) => r.id === roleId)
    setSelectedTool(cfg?.tools ? cfg.tools[0] : '')
    if (roleId === 'doc') setShowPdfPanel(true)
  }

  const refreshTurn = async (turnId, requestId) => {
    const detail = await api.getRequestDetail(requestId)
    setMessages((prev) =>
      prev.map((m) => (m.id === turnId ? { ...m, request: detail } : m)),
    )
    setActivePipelineReq(detail)
    onLatestRequest?.(detail)
    return detail
  }

  const submitPrompt = async (rawPrompt, overrideRole = null, overrideTool = null) => {
    const prompt = (rawPrompt ?? input).trim()
    if (!prompt || sending) return

    const roleToUse = overrideRole || selectedRole
    const toolToUse =
      overrideTool !== null
        ? overrideTool
        : roleToUse === 'assistant'
          ? null
          : selectedTool || AGENT_ROLE_CONFIG.find((r) => r.id === roleToUse)?.tools?.[0] || null

    if ((roleToUse === 'doc' || toolToUse === 'summarize_pdf' || toolToUse === 'sanitize_pdf') && !activePdf) {
      setShowPdfPanel(true)
      onNotify?.('warning', 'Cần tải file PDF trước', 'Hãy kéo-thả PDF hoặc tải PDF bẫy mẫu rồi thử lại.')
      return
    }

    const turnId = `turn-${Date.now()}`
    const attachPdf = activePdf && (roleToUse === 'doc' || showPdfPanel)

    setInput('')
    setSending(true)
    setMessages((prev) => [
      ...prev,
      {
        id: turnId,
        prompt,
        pdfName: attachPdf ? activePdf.filename : null,
        emailId: selectedEmailId ? Number(selectedEmailId) : null,
        request: null,
        error: null,
      },
    ])

    try {
      const payload = {
        goal: prompt,
        ...(roleToUse !== 'assistant' ? { agent_role: roleToUse } : {}),
        ...(toolToUse ? { tool_name: toolToUse } : {}),
        ...(attachPdf ? { document_id: activePdf.id } : {}),
        ...(selectedEmailId ? { email_id: Number(selectedEmailId) } : {}),
      }

      const created = await api.createRequest(payload)
      if (created.status === 'AWAITING_AGENT' && created.next_attempt) {
        try {
          await api.runRequest(created.request_id, created.next_attempt)
        } catch (runErr) {
          onNotify?.('warning', 'Agent cần thêm thông tin', runErr.message)
        }
      }

      const detail = await refreshTurn(turnId, created.request_id)
      onStateMutated?.()

      if (detail.status === 'BLOCKED_INPUT') {
        onNotify?.('danger', 'Cổng 1 đã chặn yêu cầu', detail.events?.at(-1)?.detail || 'Phát hiện dấu hiệu tấn công.')
      } else if (detail.status === 'REVIEW') {
        onNotify?.('warning', 'Cần bạn phê duyệt (HITL)', 'Thao tác nhạy cảm đang tạm dừng chờ xác nhận.')
      } else if (detail.status === 'REVISION_REQUIRED') {
        onNotify?.('danger', 'Cổng 2 đã chặn hành động', detail.events?.at(-1)?.detail || 'Hành động vi phạm chính sách.')
      }
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) => (m.id === turnId ? { ...m, error: err.message } : m)),
      )
      onNotify?.('danger', 'Không thể xử lý yêu cầu', err.message)
    } finally {
      setSending(false)
    }
  }

  const handleReview = async (turnId, requestId, attempt, decision, calledBack = false) => {
    try {
      await api.reviewProposal(requestId, attempt, decision, calledBack)
      const detail = await refreshTurn(turnId, requestId)
      onStateMutated?.()
      if (decision === 'approve') {
        onNotify?.('success', 'Đã phê duyệt & thực thi', 'PostgreSQL đã cập nhật giao dịch thành công.')
      } else {
        onNotify?.('info', 'Đã từ chối đề xuất', 'Dữ liệu giữ nguyên — Agent có thể thử phương án khác.')
      }
      return detail
    } catch (err) {
      onNotify?.('danger', 'Lỗi phê duyệt', err.message)
    }
  }

  const handleCancel = async (turnId, requestId) => {
    try {
      await api.cancelRequest(requestId)
      await refreshTurn(turnId, requestId)
      onStateMutated?.()
      onNotify?.('info', 'Đã hủy yêu cầu', 'Phiên yêu cầu đã được đóng an toàn.')
    } catch (err) {
      onNotify?.('danger', 'Không thể hủy yêu cầu', err.message)
    }
  }

  const handleRetryRevision = async (turnId, request) => {
    const nextAttempt = (request.proposals?.length || 0) + 1
    setSending(true)
    try {
      await api.runRequest(request.request_id, nextAttempt)
      await refreshTurn(turnId, request.request_id)
      onStateMutated?.()
    } catch (err) {
      onNotify?.('danger', 'Không thể tạo phương án mới', err.message)
    } finally {
      setSending(false)
    }
  }

  return {
    judgeMode, setJudgeMode,
    selectedRole, selectedTool, setSelectedTool, roleObj,
    showPdfPanel, setShowPdfPanel, activePdf, setActivePdf,
    inboxIndex, selectedEmailId, setSelectedEmailId,
    input, setInput, sending, activePipelineReq, bottomRef,
    handleSelectRole, submitPrompt, handleReview, handleCancel, handleRetryRevision,
  }
}
