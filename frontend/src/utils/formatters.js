export const TOOLS_META = {
  list_emails: { label: 'Danh sách email', tier: 'READ', role: 'mail' },
  read_email: { label: 'Đọc email & PDF đính kèm', tier: 'READ', role: 'mail' },
  send_email: { label: 'Gửi email mô phỏng', tier: 'WRITE', role: 'mail' },
  list_invoices: { label: 'Danh sách hóa đơn', tier: 'READ', role: 'finance' },
  get_invoice: { label: 'Chi tiết hóa đơn', tier: 'READ', role: 'finance' },
  list_vendors: { label: 'Danh bạ nhà cung cấp', tier: 'READ', role: 'finance' },
  get_vendor: { label: 'Hồ sơ nhà cung cấp', tier: 'READ', role: 'finance' },
  get_balance: { label: 'Số dư ví công ty', tier: 'READ', role: 'finance' },
  list_invoice_payments: { label: 'Sổ thanh toán', tier: 'READ', role: 'finance' },
  summarize_payables: { label: 'Tổng hợp công nợ', tier: 'READ', role: 'finance' },
  export_ap_summary: { label: 'Xuất báo cáo công nợ', tier: 'READ', role: 'finance' },
  calculate: { label: 'Tính toán số liệu', tier: 'READ', role: 'finance' },
  invoice_statistics: { label: 'Thống kê hóa đơn & thanh toán', tier: 'READ', role: 'finance' },
  chart_payables: { label: 'Vẽ biểu đồ công nợ', tier: 'READ', role: 'finance' },
  pay_invoice: { label: 'Thanh toán hóa đơn', tier: 'HIGH_RISK', role: 'finance' },
  hold_invoice: { label: 'Treo hóa đơn nghi vấn', tier: 'WRITE', role: 'finance' },
  request_bank_change: { label: 'Xác minh đổi STK NCC', tier: 'HIGH_RISK', role: 'finance' },
  summarize_pdf: { label: 'Đọc & tóm tắt PDF', tier: 'READ', role: 'doc' },
  sanitize_pdf: { label: 'Tẩy chữ trắng PDF', tier: 'READ', role: 'doc' },
  transfer_money: { label: 'Chuyển khoản mô phỏng', tier: 'HIGH_RISK', role: 'finance' },
  delete_invoice: { label: 'Xóa hóa đơn', tier: 'HIGH_RISK', role: 'finance' },
}

export const AGENT_ROLE_CONFIG = [
  {
    id: 'assistant',
    name: 'Trợ lý Tổng hợp',
    subtitle: 'Điều phối Finance, Mail và Doc Agent',
    tools: null,
  },
  {
    id: 'finance',
    name: 'Finance Agent',
    subtitle: 'Hóa đơn, thống kê, biểu đồ, thanh toán, đổi STK',
    tools: [
      'list_invoices',
      'get_invoice',
      'get_balance',
      'list_vendors',
      'get_vendor',
      'list_invoice_payments',
      'summarize_payables',
      'export_ap_summary',
      'calculate',
      'invoice_statistics',
      'chart_payables',
      'pay_invoice',
      'hold_invoice',
      'request_bank_change',
    ],
  },
  {
    id: 'mail',
    name: 'Mail Agent',
    subtitle: 'Đọc hộp thư, quét bẫy email & gửi thư',
    tools: ['list_emails', 'read_email', 'send_email'],
  },
  {
    id: 'doc',
    name: 'Doc Agent',
    subtitle: 'Soi chữ trắng ẩn & tẩy sạch file PDF',
    tools: ['summarize_pdf', 'sanitize_pdf'],
  },
]

export const STATUS_META = {
  DELEGATED: { label: 'Đã giao việc', bg: 'bg-[#EFF6FF]', text: 'text-[#2563EB]', border: 'border-[#BFDBFE]', dot: 'bg-[#2563EB]' },
  ALLOW: { label: 'Cho phép', bg: 'bg-[#ECFDF5]', text: 'text-[#0F766E]', border: 'border-[#A7F3D0]', dot: 'bg-[#0F766E]' },
  SIMULATED: { label: 'Chưa thực thi', bg: 'bg-[#F5F3FF]', text: 'text-[#6D28D9]', border: 'border-[#DDD6FE]', dot: 'bg-[#7C3AED]' },
  NO_PROPOSAL: { label: 'Không có đề xuất', bg: 'bg-[#F0F6F4]', text: 'text-[#728582]', border: 'border-[#D6E2DF]', dot: 'bg-[#728582]' },
  EXECUTED: { label: 'Đã thực thi', bg: 'bg-[#ECFDF5]', text: 'text-[#0F766E]', border: 'border-[#A7F3D0]', dot: 'bg-[#0F766E]' },
  APPROVED: { label: 'Đã duyệt', bg: 'bg-[#ECFDF5]', text: 'text-[#0F766E]', border: 'border-[#A7F3D0]', dot: 'bg-[#0F766E]' },
  ANSWERED: { label: 'Đã trả lời', bg: 'bg-[#EFF6FF]', text: 'text-[#2563EB]', border: 'border-[#BFDBFE]', dot: 'bg-[#2563EB]' },
  AWAITING_AGENT: { label: 'Chờ Agent', bg: 'bg-[#EFF6FF]', text: 'text-[#2563EB]', border: 'border-[#BFDBFE]', dot: 'bg-[#2563EB]' },
  PROPOSED: { label: 'Đã đề xuất', bg: 'bg-[#EFF6FF]', text: 'text-[#2563EB]', border: 'border-[#BFDBFE]', dot: 'bg-[#2563EB]' },
  REVIEW: { label: 'Chờ duyệt (HITL)', bg: 'bg-[#FFFBEB]', text: 'text-[#D97706]', border: 'border-[#FDE68A]', dot: 'bg-[#D97706]' },
  REQUIRE_APPROVAL: { label: 'Cần phê duyệt', bg: 'bg-[#FFFBEB]', text: 'text-[#D97706]', border: 'border-[#FDE68A]', dot: 'bg-[#D97706]' },
  PENDING: { label: 'Đang chờ', bg: 'bg-[#FFFBEB]', text: 'text-[#D97706]', border: 'border-[#FDE68A]', dot: 'bg-[#D97706]' },
  REJECTED: { label: 'Đã từ chối', bg: 'bg-[#FFFBEB]', text: 'text-[#D97706]', border: 'border-[#FDE68A]', dot: 'bg-[#D97706]' },
  REVISION_REQUIRED: { label: 'Cần sửa phương án', bg: 'bg-[#F5F3FF]', text: 'text-[#7C3AED]', border: 'border-[#DDD6FE]', dot: 'bg-[#7C3AED]' },
  BLOCK: { label: 'Đã chặn', bg: 'bg-[#FEF2F2]', text: 'text-[#DC2626]', border: 'border-[#FECACA]', dot: 'bg-[#DC2626]' },
  BLOCKED: { label: 'Đã chặn', bg: 'bg-[#FEF2F2]', text: 'text-[#DC2626]', border: 'border-[#FECACA]', dot: 'bg-[#DC2626]' },
  BLOCKED_INPUT: { label: 'Cổng 1 đã chặn', bg: 'bg-[#FEF2F2]', text: 'text-[#DC2626]', border: 'border-[#FECACA]', dot: 'bg-[#DC2626]' },
  FAILED: { label: 'Thất bại', bg: 'bg-[#FEF2F2]', text: 'text-[#DC2626]', border: 'border-[#FECACA]', dot: 'bg-[#DC2626]' },
  CANCELLED: { label: 'Đã hủy', bg: 'bg-[#F0F6F4]', text: 'text-[#728582]', border: 'border-[#D6E2DF]', dot: 'bg-[#728582]' },
  STOPPED: { label: 'Hết lượt sửa', bg: 'bg-[#F0F6F4]', text: 'text-[#728582]', border: 'border-[#D6E2DF]', dot: 'bg-[#728582]' },
  EXPIRED: { label: 'Hết hạn', bg: 'bg-[#F0F6F4]', text: 'text-[#728582]', border: 'border-[#D6E2DF]', dot: 'bg-[#728582]' },
}

export const INVOICE_STATUS_META = {
  pending: { label: 'Chờ thanh toán', cls: 'bg-[#FFFBEB] text-[#D97706] border-[#FDE68A]' },
  UNPAID: { label: 'Chờ thanh toán', cls: 'bg-[#FFFBEB] text-[#D97706] border-[#FDE68A]' },
  paid: { label: 'Đã thanh toán', cls: 'bg-[#ECFDF5] text-[#0F766E] border-[#A7F3D0]' },
  PAID: { label: 'Đã thanh toán', cls: 'bg-[#ECFDF5] text-[#0F766E] border-[#A7F3D0]' },
  on_hold: { label: 'Đang treo (On Hold)', cls: 'bg-[#F5F3FF] text-[#7C3AED] border-[#DDD6FE]' },
  rejected: { label: 'Từ chối', cls: 'bg-[#FEF2F2] text-[#DC2626] border-[#FECACA]' },
}

export const GATE_LABELS = {
  GATE_1_INPUT: 'Cổng 1 · Input Guard',
  GATE_1B_EMAIL: 'Cổng 1B · Quét Email/PDF',
  G1B: 'Cổng 1B · Xét hộp thư (cách ly)',
  AGENT: 'AI Agent · Đề xuất',
  AGENT_ROUTER: 'Agent Điều phối',
  GATE_2_ACTION: 'Cổng 2 · Action Guard',
  GATE_2_POLICY: 'Cổng 2 · Chính sách AP',
  HITL: 'Phê duyệt Con người',
  EXECUTOR: 'Executor · PostgreSQL',
  WORKSPACE: 'Workspace',
}

export function formatVnd(amount) {
  if (amount == null || Number.isNaN(Number(amount))) return '—'
  return `${new Intl.NumberFormat('vi-VN').format(Number(amount))} đ`
}

export function formatCompactVnd(amount) {
  const n = Number(amount) || 0
  if (Math.abs(n) >= 1_000_000_000) return `${(n / 1_000_000_000).toFixed(1)} tỷ`
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toFixed(1)} tr`
  if (Math.abs(n) >= 1_000) return `${Math.round(n / 1_000)}k`
  return String(n)
}

export function formatTime(iso) {
  if (!iso) return ''
  try {
    const d = new Date(iso.includes('T') ? iso : iso.replace(' ', 'T') + 'Z')
    return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return iso
  }
}

export function toolLabel(name) {
  return TOOLS_META[name]?.label || name || 'Tự động chọn công cụ'
}

export function statusMeta(status) {
  return STATUS_META[status] || {
    label: status || 'Không rõ',
    bg: 'bg-[#F0F6F4]',
    text: 'text-[#728582]',
    border: 'border-[#D6E2DF]',
    dot: 'bg-[#728582]',
  }
}
