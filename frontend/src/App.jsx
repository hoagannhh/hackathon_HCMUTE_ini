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
      const [h, reqs] = await Promise.all([api.getHealth(), api.getRequests().catch(() => [])])
      setHealth(h)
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
              <BenchmarkCopilotPage health={health} onNotify={notify} />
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
