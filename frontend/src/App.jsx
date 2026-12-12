import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { api } from './api/client'
import RequestDrawer from './components/RequestDrawer'
import Sidebar from './components/Sidebar'
import ToastStack from './components/ToastStack'
import AssistantChatPage from './pages/AssistantChatPage'
import BenchmarkCopilotPage from './pages/BenchmarkCopilotPage'
import LivePipelinePage from './pages/LivePipelinePage'
import WorkspaceDataPage from './pages/WorkspaceDataPage'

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
      if (jm) setJevMode(jm)
      setPendingCount((reqs || []).filter((r) => r.status === 'REVIEW').length)
    } catch {
      setHealth({ ok: false })
    } finally {
      setRefreshingHealth(false)
    }
  }, [])

  useEffect(() => {
    fetchMeta()
  }, [fetchMeta])

  const handleToggleJev = useCallback(
    async (enabled) => {
      setTogglingJev(true)
      try {
        const res = await api.setJevMode(enabled)
        setJevMode(res)
        notify(
          res.enabled ? 'success' : 'info',
          res.enabled ? 'Đã bật Jev API (System One)' : 'Đã chuyển sang Guard dự phòng',
          res.enabled
            ? 'Cổng 1A, 1B và Cổng 2 sẽ gọi Jev API kết hợp chính sách AP.'
            : 'Các cổng đang chạy chính sách nội bộ & heuristic độ trễ <1ms.',
        )
      } catch (err) {
        notify('warning', 'Không thể đổi trạng thái Jev API', err.message)
      } finally {
        setTogglingJev(false)
      }
    },
    [notify],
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

  return (
    <div className="flex h-screen w-full overflow-hidden bg-white text-[#152B2A]">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        health={health}
        jevMode={jevMode}
        togglingJev={togglingJev}
        onToggleJev={handleToggleJev}
        pendingCount={pendingCount}
        onRefreshHealth={fetchMeta}
        refreshing={refreshingHealth}
      />

      <main className="relative min-w-0 flex-1 overflow-hidden bg-white">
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
                messages={chatMessages}
                setMessages={setChatMessages}
                onLatestRequest={setLatestRequest}
                onInspectRequest={setDrawerRequest}
                onStateMutated={handleStateMutated}
                onNotify={notify}
              />
            )}

            {activeTab === 'pipeline' && (
              <LivePipelinePage
                latestRequest={latestRequest}
                jevMode={jevMode}
                togglingJev={togglingJev}
                onToggleJev={handleToggleJev}
                onInspectRequest={setDrawerRequest}
                onNotify={notify}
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
              <BenchmarkCopilotPage health={health} jevMode={jevMode} onNotify={notify} />
            )}
          </motion.div>
        </AnimatePresence>
      </main>

      <RequestDrawer request={drawerRequest} onClose={() => setDrawerRequest(null)} />
      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  )
}
