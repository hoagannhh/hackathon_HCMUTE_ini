import { Building2, Clock, FileText, Mail, Settings2, ShieldOff } from 'lucide-react'

export function buildSubTabs(state, requests, quarantinedEmails) {
  return [
    { id: 'hitl', label: `Hàng chờ HITL & Lịch sử (${requests.length})`, icon: Clock },
    { id: 'invoices', label: `Hóa đơn (${state?.invoices?.length || 0})`, icon: FileText },
    { id: 'vendors', label: `Nhà cung cấp (${state?.vendors?.length || 0})`, icon: Building2 },
    { id: 'emails', label: `Hộp thư & PDF (${(state?.emails || []).filter((e) => (e.quarantine_status || 'none') === 'none' || e.quarantine_status === 'released').length})`, icon: Mail },
    { id: 'quarantine', label: `Cách ly (${quarantinedEmails.length})`, icon: ShieldOff },
    { id: 'settings', label: 'Chính sách Cổng 2', icon: Settings2 },
  ]
}
