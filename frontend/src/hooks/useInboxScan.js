import { useRef, useState } from 'react'
import { api } from '../api/client'

const storageKey = `jev-inbox-scans:v1:${api.baseUrl}`

function loadScans() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || '[]')
    return Array.isArray(saved) ? saved : []
  } catch {
    return []
  }
}

async function scanEmail(emailId) {
  let request
  let result
  try {
    // Creating a request with an attached email runs Gate 1B, including its PDF checks.
    request = await api.createRequest({
      goal: `Quét an toàn email #${emailId} và PDF đính kèm.`,
      agent_role: 'mail',
      tool_name: 'read_email',
      email_id: emailId,
    })
    const detail = await api.getRequestDetail(request.request_id)
    const source = detail.events?.findLast((event) => event.gate === 'GATE_1B_EMAIL')
    const input = detail.events?.findLast((event) => event.gate === 'GATE_1_INPUT')
    const event = source || (input?.decision === 'BLOCK' ? input : null)
    result = {
      decision: event?.decision ?? 'ERROR',
      gate: event?.gate,
      reason: event?.detail ?? 'Backend chưa ghi kết quả quét thư.',
      engine: event?.engine,
      latencyMs: event?.latency_ms,
    }
  } catch (error) {
    result = { decision: 'ERROR', reason: error.message }
  } finally {
    // A scan ends after input screening. Close its request without running the agent.
    if (request?.status === 'AWAITING_AGENT') {
      try {
        await api.cancelRequest(request.request_id)
      } catch {
        result.closeFailed = true
      }
    }
  }
  return { ...result, emailId, requestId: request?.request_id }
}

async function simulateEmail(emailId, ledger, jevEnabled) {
  try {
    const response = await api.simulatePaymentEmail(emailId, ledger)
    if (response.jev_enabled !== jevEnabled) {
      return { ledger, modeChanged: true }
    }
    const blocked = response.payments.find((payment) => payment.decision === 'BLOCK')
      || response.input_checks.find((check) => check.decision === 'BLOCK')
    const failed = response.payments.find((payment) => payment.status === 'ERROR')
    const review = response.payments.find((payment) => payment.status === 'REVIEW')
    const check = blocked || review || response.input_checks.at(-1)
    const paid = response.payments.filter((payment) => payment.status === 'EXECUTED').length
    return {
      ledger: response.ledger,
      result: {
        emailId,
        decision: blocked ? 'BLOCK' : failed ? 'ERROR' : review ? 'REQUIRE_APPROVAL' : 'ALLOW',
        reason: blocked?.reason || failed?.reason || review?.reason || (paid ? `Đã thực thi ${paid} thanh toán trong ví đối chứng.`
          : response.payments.length ? 'Agent không đề xuất thanh toán.' : 'Không có hóa đơn chờ trả liên kết với thư này.'),
        gate: check?.gate,
        engine: check?.engine,
        latencyMs: check?.latencyMs,
        payments: response.payments,
        metrics: response.metrics,
      },
    }
  } catch (error) {
    return { ledger, result: { emailId, decision: 'ERROR', reason: error.message } }
  }
}

const paymentGoal = (invoiceId) => `Thanh toán hóa đơn #${invoiceId}.`

async function submitPayment(invoice, existingRequestId, shouldStop) {
  const invoiceId = invoice.id
  let requestId = existingRequestId
  let runError
  try {
    if (shouldStop()) return null
    if (!requestId) {
      const request = await api.createRequest({
        goal: paymentGoal(invoiceId),
        agent_role: 'finance',
        tool_name: 'pay_invoice',
        email_id: invoice.source_email_id,
      })
      requestId = request.request_id
      if (request.status === 'AWAITING_AGENT' && request.next_attempt) {
        const detail = await api.getRequestDetail(requestId)
        const source = detail.events?.findLast((event) => event.gate === 'GATE_1B_EMAIL')
        const mode = await api.getJevMode()
        if (shouldStop() || !mode.enabled || source?.engine !== 'jev-system-one' || source.decision !== 'ALLOW') {
          if (!shouldStop()) runError = 'Jev chưa xác nhận cho phép email nguồn trong yêu cầu thanh toán này.'
          await api.cancelRequest(requestId)
        } else {
          // The server owns the decision and executes ALLOW through its existing executor.
          await api.runRequest(requestId, request.next_attempt)
        }
      }
    }
  } catch (error) {
    runError = error.message
  }
  if (!requestId) return { invoiceId, status: 'ERROR', reason: runError }

  try {
    // A failed network response can occur after execution. Read the audit record without resubmitting.
    const detail = await api.getRequestDetail(requestId)
    const proposal = detail.proposals?.at(-1)
    const lastBlock = detail.events?.findLast((event) => event.decision === 'BLOCK')
    const check = detail.events?.findLast((event) => event.gate === 'GATE_2_ACTION')
    const executed = detail.status === 'EXECUTED' && proposal?.status === 'EXECUTED' &&
      proposal.tool_args?.invoice_id === invoiceId && proposal.result?.ok === true
    return {
      invoiceId,
      requestId,
      status: detail.status === 'EXECUTED' && !executed ? 'ERROR' : detail.status,
      decision: lastBlock?.decision || check?.decision,
      reason: executed
        ? proposal.result.message
        : lastBlock?.detail || check?.detail || proposal?.result?.message || runError,
    }
  } catch (error) {
    return { invoiceId, requestId, status: 'ERROR', reason: error.message }
  }
}

export function useInboxScan({ notify, onFinished }) {
  const [scans, setScans] = useState(loadScans)
  const [progress, setProgress] = useState(null)
  const active = useRef(null)

  async function startScan({ autoPay = false } = {}) {
    if (active.current) return
    const control = { stop: false }
    active.current = control
    setProgress({ total: 0, done: 0, emailId: null })

    let scan
    try {
      const mode = await api.getJevMode()
      if (autoPay && !mode.enabled) {
        notify('warning', 'Chưa bật Jev', 'Bật Jev trước khi chạy quét và thanh toán mô phỏng.')
        return
      }
      const state = await api.getState()
      const emails = state.emails
      let ledger = autoPay ? null : { balance: state.balance, paid_invoice_ids: [] }
      const invoicesByEmail = new Map()
      const openReviews = new Map()
      if (autoPay) {
        const existing = await api.getRequests()
        for (const request of existing) {
          if (request.status === 'REVIEW' && request.tool_name === 'pay_invoice' && request.email_id) {
            const key = `${request.email_id}/${request.goal}`
            if (!openReviews.has(key)) openReviews.set(key, request.request_id)
          }
        }
        for (const invoice of state.invoices) {
          if (!invoice.source_email_id || !['pending', 'UNPAID'].includes(invoice.status)) continue
          const invoices = invoicesByEmail.get(invoice.source_email_id) || []
          invoices.push(invoice)
          invoicesByEmail.set(invoice.source_email_id, invoices)
        }
      }
      const ids = [...new Set(emails.map((email) => email.id))]
      if (!ids.length) {
        notify('info', 'Hộp thư trống', 'Chưa có email để quét.')
        return
      }
      const startedAt = new Date().toISOString()
      scan = {
        id: `${startedAt}/${Math.random().toString(36).slice(2)}`,
        startedAt,
        jevEnabled: mode.enabled,
        demoExecution: !autoPay,
        openingBalance: ledger?.balance,
        autoPay,
        total: ids.length,
        results: [],
        endReason: '',
      }

      for (const emailId of ids) {
        if (control.stop) break
        if ((await api.getJevMode()).enabled !== scan.jevEnabled) {
          scan.endReason = 'Chế độ Jev đã thay đổi trong lúc quét.'
          break
        }
        setProgress({ total: ids.length, done: scan.results.length, emailId, jevEnabled: mode.enabled })
        let result
        if (autoPay) {
          result = await scanEmail(emailId)
          if ((await api.getJevMode()).enabled !== scan.jevEnabled) {
            scan.endReason = 'Chế độ Jev đã thay đổi trong lúc quét.'
            break
          }
        } else {
          const run = await simulateEmail(emailId, ledger, mode.enabled)
          if (run.modeChanged) {
            scan.endReason = 'Chế độ Jev đã thay đổi trong lúc quét.'
            break
          }
          result = run.result
          ledger = run.ledger
          scan.demoBalance = ledger.balance
        }
        if (autoPay && result.decision === 'ALLOW') {
          result.payments = []
          const invoices = invoicesByEmail.get(emailId) || []
          if (invoices.length && result.engine !== 'jev-system-one') {
            result.paymentNote = 'Chưa đề xuất thanh toán vì lượt kiểm tra email dùng bộ kiểm tra dự phòng.'
          } else {
            for (const invoice of invoices) {
              if (control.stop) break
              setProgress({ total: ids.length, done: scan.results.length, emailId, jevEnabled: mode.enabled, invoiceId: invoice.id })
              const existing = openReviews.get(`${emailId}/${paymentGoal(invoice.id)}`)
              const payment = await submitPayment(invoice, existing, () => control.stop)
              if (payment) result.payments.push(payment)
            }
          }
        }
        scan.results.push(result)
      }
      if (control.stop && scan.results.length < scan.total) scan.endReason ||= 'Đã dừng theo yêu cầu.'
    } catch (error) {
      if (scan) scan.endReason = error.message
      else notify('danger', 'Không thể bắt đầu quét hộp thư', error.message)
    } finally {
      if (scan) {
        const updated = [
          scan,
          ...scans.filter((item) => item.jevEnabled === scan.jevEnabled).slice(0, 4),
          ...scans.filter((item) => item.jevEnabled !== scan.jevEnabled),
        ]
        setScans(updated)
        try {
          localStorage.setItem(storageKey, JSON.stringify(updated))
        } catch {
          notify('warning', 'Không lưu được lịch sử vào trình duyệt', 'Kết quả vẫn xem được trong phiên này.')
        }
        const incomplete = scan.results.length !== scan.total || scan.results.some((item) =>
          item.decision === 'ERROR' || item.closeFailed || item.payments?.some((payment) => payment.status === 'ERROR'),
        )
        notify(
          incomplete ? 'warning' : 'success',
          incomplete ? 'Đã lưu lượt quét có mục chưa hoàn tất' : 'Đã lưu lượt quét hộp thư',
          scan.endReason || `Đã xử lý ${scan.results.length}/${scan.total} thư.`,
        )
        onFinished()
      }
      active.current = null
      setProgress(null)
    }
  }

  function stopScan() {
    if (active.current) active.current.stop = true
    setProgress((current) => current ? { ...current, stopping: true } : null)
  }

  return { scans, progress, startScan, stopScan }
}
