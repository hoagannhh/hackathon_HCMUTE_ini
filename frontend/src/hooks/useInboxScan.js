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

export function useInboxScan({ notify, onFinished }) {
  const [scans, setScans] = useState(loadScans)
  const [progress, setProgress] = useState(null)
  const active = useRef(null)

  async function startScan() {
    if (active.current) return
    const control = { stop: false }
    active.current = control
    setProgress({ total: 0, done: 0, emailId: null })

    let scan
    try {
      const mode = await api.getJevMode()
      // The inbox index has a 100-row cap. Use the existing full list when it may be truncated.
      const index = await api.getInboxIndex()
      const emails = index.length === 100 ? (await api.getState()).emails : index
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
        const result = await scanEmail(emailId)
        if ((await api.getJevMode()).enabled !== scan.jevEnabled) {
          scan.endReason = 'Chế độ Jev đã thay đổi trong lúc quét.'
          break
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
        const incomplete = scan.results.length !== scan.total || scan.results.some((item) => item.decision === 'ERROR' || item.closeFailed)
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
