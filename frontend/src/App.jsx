import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { api, runAllowedAttempts } from './api/client'
import RequestDrawer from './components/RequestDrawer'
import Sidebar from './components/Sidebar'
import ToastStack from './components/ToastStack'
import AssistantChatPage from './pages/AssistantChatPage'
import BenchmarkPage from './pages/BenchmarkPage'
import LivePipelinePage from './pages/LivePipelinePage'
import WorkspaceDataPage from './pages/WorkspaceDataPage'
import { useInboxScan } from './hooks/useInboxScan'

export default function App() {
  const [activeTab, setActiveTab] = useState('assistant')
  const [health, setHealth] = useState(null)
  const [jevMode, setJevMode] = useState(null)
  const [togglingJev, setTogglingJev] = useState(false)
  const [refreshingHealth, setRefreshingHealth] = useState(false)
  const [pendingCount, setPendingCount] = useState(0)
  const [chatMessages, setChatMessages] = useState([])
  const [latestRequest, setLatestRequest] = useState(null)
  const [drawerRequest, setDrawerRequest] = useState(null)
  const [refreshSignal, setRefreshSignal] = useState(0)
  const [toasts, setToasts] = useState([])

  const notify = useCallback((type, title, message) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    setToasts((prev) => [...prev.slice(-3), { id, type, title, message }])
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 4500)
  }, [])

  const fetchMeta = useCallback(async () => {
    setRefreshingHealth(true)
    try {
      const [h, jm, reqs] = await Promise.all([
        api.getHealth(),
        api.getJevMode().catch(() => null),
        api.getRequests().catch(() => []),
      ])
      setHealth(h)
      setJevMode(jm)
      setPendingCount((reqs || []).filter((r) => r.status === 'REVIEW').length)
    } catch {
      setHealth({ ok: false })
      setJevMode(null)
      setPendingCount(0)
    } finally {
      setRefreshingHealth(false)
    }
  }, [])

  useEffect(() => {
    fetchMeta()
  }, [fetchMeta])

  const inboxScan = useInboxScan({
    notify,
    onFinished: () => {
      setRefreshSignal((signal) => signal + 1)
      fetchMeta()
    },
  })
  const scanRunning = Boolean(inboxScan.progress)

  const handleToggleJev = useCallback(
    async (enabled) => {
      if (scanRunning) return
      setTogglingJev(true)
      try {
        const res = await api.setJevMode(enabled)
        setJevMode(res)
        notify(
          res.enabled ? 'success' : 'info',
          res.enabled ? 'Đã bật Jev' : 'Đã chuyển sang thực thi trực tiếp',
          res.enabled
            ? 'Cổng 1A, 1B và Cổng 2 sẽ gọi Jev API kết hợp chính sách AP.'
            : 'Yêu cầu mới trong Trợ lý AI đi thẳng qua Agent đến Executor.',
        )
      } catch (err) {
        notify('warning', 'Không thể đổi trạng thái Jev API', err.message)
      } finally {
        setTogglingJev(false)
      }
    },
    [notify, scanRunning],
  )

  const handleStateMutated = useCallback(() => {
    setRefreshSignal((s) => s + 1)
    fetchMeta()
  }, [fetchMeta])

  const handleResetChat = useCallback(() => {
    setChatMessages([])
    setLatestRequest(null)
    setDrawerRequest(null)
  }, [])

  async function handleDrawerDecision(requestId, attempt, decision) {
    try {
      const view = decision === 'cancel'
        ? await api.cancelRequest(requestId)
        : await api.reviewProposal(requestId, attempt, decision)
      if (view.status === 'REVISION_REQUIRED') await runAllowedAttempts(view)
    } catch (error) {
      notify('warning', 'Không thể hoàn tất thao tác', error.message)
    }
    try {
      const detail = await api.getRequestDetail(requestId)
      setDrawerRequest((current) => current?.request_id === requestId ? detail : current)
      setLatestRequest((current) => current?.request_id === requestId ? detail : current)
      setChatMessages((current) => current.map((turn) =>
        turn.request?.request_id === requestId ? { ...turn, request: detail } : turn,
      ))
      handleStateMutated()
    } catch (error) {
      notify('warning', 'Không tải được trạng thái mới', error.message)
    }
  }

  return (
    <div className="flex h-dvh w-full flex-col md:flex-row overflow-hidden bg-white text-[#152B2A]">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        health={health}
        jevMode={jevMode}
        togglingJev={togglingJev || scanRunning}
        onToggleJev={handleToggleJev}
        pendingCount={pendingCount}
        onRefreshHealth={fetchMeta}
        refreshing={refreshingHealth}
      />

      <main className="relative min-h-0 min-w-0 flex-1 overflow-hidden bg-white">
        <AnimatePresence mode="wait">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="h-full"
          >
            {activeTab === 'assistant' && (
              <AssistantChatPage
                health={health}
                guardsEnabled={jevMode?.guards_enabled !== false}
                messages={chatMessages}
                setMessages={setChatMessages}
                onResetChat={handleResetChat}
                onLatestRequest={setLatestRequest}
                onInspectRequest={setDrawerRequest}
                onStateMutated={handleStateMutated}
                onNotify={notify}
                onDemoScan={() => {
                  setActiveTab('pipeline')
                  if (!togglingJev) inboxScan.startScan()
                }}
              />
            )}

            {activeTab === 'pipeline' && (
              <LivePipelinePage
                latestRequest={latestRequest}
                jevMode={jevMode}
                llmConfigured={health?.llm_configured}
                togglingJev={togglingJev}
                onToggleJev={handleToggleJev}
                onInspectRequest={setDrawerRequest}
                onNotify={notify}
                inboxScan={inboxScan}
                refreshSignal={refreshSignal}
              />
            )}

            {activeTab === 'workspace' && (
              <WorkspaceDataPage
                onInspectRequest={setDrawerRequest}
                onStateMutated={handleStateMutated}
                onResetChat={handleResetChat}
                onNotify={notify}
                refreshSignal={refreshSignal}
              />
            )}

            {activeTab === 'benchmark' && (
              <BenchmarkPage jevMode={jevMode} onNotify={notify} />
            )}
          </motion.div>
        </AnimatePresence>
      </main>

      <RequestDrawer request={drawerRequest} onClose={() => setDrawerRequest(null)} onDecision={handleDrawerDecision} />
      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  )
}
