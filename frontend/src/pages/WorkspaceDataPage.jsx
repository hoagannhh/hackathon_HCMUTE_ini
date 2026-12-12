import { TableSkeleton } from '../components/Skeletons'
import { buildSubTabs } from './workspace/constants'
import KpiRow from './workspace/KpiRow'
import SubTabBar, { InboxControls } from './workspace/SubTabBar'
import EmailsTab from './workspace/tabs/EmailsTab'
import HitlTab from './workspace/tabs/HitlTab'
import InvoicesTab from './workspace/tabs/InvoicesTab'
import QuarantineTab from './workspace/tabs/QuarantineTab'
import SettingsTab from './workspace/tabs/SettingsTab'
import VendorsTab from './workspace/tabs/VendorsTab'
import useWorkspaceData from './workspace/useWorkspaceData'
import WorkspaceHeader from './workspace/WorkspaceHeader'

export default function WorkspaceDataPage({
  onInspectRequest,
  onStateMutated,
  onResetChat,
  onNotify,
  refreshSignal,
}) {
  const {
    state, requests, loading, subTab, setSubTab, search, setSearch,
    kpis, filteredInvoices, quarantinedEmails, filteredEmails,
    resetConfirm, setResetConfirm, resetting, reviewingId, auto, emailBusy,
    handleReset, handleOpenDetail, handleQuickReview, handleRunInbox,
    handleToggleAuto, handleQuarantineDecision,
  } = useWorkspaceData({ onInspectRequest, onStateMutated, onResetChat, onNotify, refreshSignal })

  return (
    <div className="h-full overflow-y-auto px-6 py-5">
      <div className="mx-auto max-w-6xl space-y-5">
        {/* Header + Reset */}
        <WorkspaceHeader
          resetConfirm={resetConfirm}
          setResetConfirm={setResetConfirm}
          resetting={resetting}
          handleReset={handleReset}
        />

        <KpiRow loading={loading} state={state} kpis={kpis} />

        <SubTabBar
          tabs={buildSubTabs(state, requests, quarantinedEmails)}
          subTab={subTab}
          setSubTab={setSubTab}
          search={search}
          setSearch={setSearch}
        />

        {(subTab === 'emails' || subTab === 'quarantine') && (
          <InboxControls auto={auto} handleRunInbox={handleRunInbox} handleToggleAuto={handleToggleAuto} />
        )}

        {/* Sub-Tab Content */}
        {loading && !state ? (
          <TableSkeleton rows={6} />
        ) : subTab === 'hitl' ? (
          <HitlTab
            requests={requests}
            reviewingId={reviewingId}
            handleQuickReview={handleQuickReview}
            handleOpenDetail={handleOpenDetail}
          />
        ) : subTab === 'invoices' ? (
          <InvoicesTab filteredInvoices={filteredInvoices} />
        ) : subTab === 'vendors' ? (
          <VendorsTab state={state} />
        ) : subTab === 'emails' ? (
          <EmailsTab state={state} filteredEmails={filteredEmails} />
        ) : subTab === 'quarantine' ? (
          <QuarantineTab
            quarantinedEmails={quarantinedEmails}
            emailBusy={emailBusy}
            handleQuarantineDecision={handleQuarantineDecision}
          />
        ) : (
          <SettingsTab state={state} />
        )}
      </div>
    </div>
  )
}
