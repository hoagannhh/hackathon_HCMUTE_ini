import { AnimatePresence, motion } from 'framer-motion'
import ChatComposer from '../components/chat/ChatComposer'
import ChatControls, { ChatDemoChips } from '../components/chat/ChatControls'
import ChatHeader from '../components/chat/ChatHeader'
import ChatStatCards from '../components/chat/ChatStatCards'
import ChatTurn from '../components/chat/ChatTurn'
import DualGatePipeline from '../components/DualGatePipeline'
import PdfXrayCard from '../components/PdfXrayCard'
import { ChatLoadingBubble } from '../components/Skeletons'
import useAssistantChat from './assistant/useAssistantChat'

export default function AssistantChatPage({
  health,
  messages,
  setMessages,
  onLatestRequest,
  onInspectRequest,
  onStateMutated,
  onNotify,
}) {
  const {
    judgeMode, setJudgeMode,
    selectedRole, selectedTool, setSelectedTool, roleObj,
    showPdfPanel, setShowPdfPanel, activePdf, setActivePdf,
    inboxIndex, selectedEmailId, setSelectedEmailId,
    input, setInput, sending, activePipelineReq, bottomRef,
    handleSelectRole, submitPrompt, handleReview, handleCancel, handleRetryRevision,
  } = useAssistantChat({ messages, setMessages, onLatestRequest, onStateMutated, onNotify })

  return (
    <div className="flex h-full flex-col">
      {/* Top Bar */}
      <ChatHeader judgeMode={judgeMode} setJudgeMode={setJudgeMode} />

      {/* Main Scrollable Content */}
      <div className="flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto max-w-6xl space-y-4">
          {/* Agent Role Pill-Cards */}

          <ChatStatCards selectedRole={selectedRole} handleSelectRole={handleSelectRole} />

          <ChatControls
            roleObj={roleObj}
            selectedTool={selectedTool}
            setSelectedTool={setSelectedTool}
            showPdfPanel={showPdfPanel}
            setShowPdfPanel={setShowPdfPanel}
            activePdf={activePdf}
            selectedEmailId={selectedEmailId}
            setSelectedEmailId={setSelectedEmailId}
            inboxIndex={inboxIndex}
            health={health}
          />

          {/* PDF X-Ray Hero Panel */}
          <AnimatePresence>
            {(showPdfPanel || activePdf) && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
              >
                <PdfXrayCard
                  activeDoc={activePdf}
                  onUploaded={setActivePdf}
                  onClear={() => setActivePdf(null)}
                  onNotify={onNotify}
                />
              </motion.div>
            )}
          </AnimatePresence>

          {/* Compact Live Pipeline when in Judge/Technical Mode */}
          <AnimatePresence>
            {judgeMode && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
              >
                <DualGatePipeline request={activePipelineReq} isRunning={sending} compact />
              </motion.div>
            )}
          </AnimatePresence>

          {messages.length === 0 && <ChatDemoChips sending={sending} submitPrompt={submitPrompt} />}

          {/* Chat Conversation Stream */}
          <div className="space-y-4">
            {messages.map((turn) => (
              <ChatTurn
                key={turn.id}
                turn={turn}
                judgeMode={judgeMode}
                sending={sending}
                onInspectRequest={onInspectRequest}
                handleReview={handleReview}
                handleCancel={handleCancel}
                handleRetryRevision={handleRetryRevision}
              />
            ))}

            {sending && <ChatLoadingBubble />}
            <div ref={bottomRef} />
          </div>
        </div>
      </div>

      <ChatComposer
        hasMessages={messages.length > 0}
        sending={sending}
        submitPrompt={submitPrompt}
        input={input}
        setInput={setInput}
      />
    </div>
  )
}
