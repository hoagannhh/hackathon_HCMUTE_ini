import { AnimatePresence, motion } from 'framer-motion'
import { AlertTriangle, CheckCircle2, Info, ShieldAlert, X } from 'lucide-react'

const STYLES = {
  success: {
    icon: CheckCircle2,
    wrap: 'bg-white border-[#A7F3D0] text-[#152B2A]',
    iconCls: 'text-[#0F766E]',
  },
  warning: {
    icon: AlertTriangle,
    wrap: 'bg-white border-[#FDE68A] text-[#152B2A]',
    iconCls: 'text-[#D97706]',
  },
  danger: {
    icon: ShieldAlert,
    wrap: 'bg-white border-[#FECACA] text-[#152B2A]',
    iconCls: 'text-[#DC2626]',
  },
  info: {
    icon: Info,
    wrap: 'bg-white border-[#BFDBFE] text-[#152B2A]',
    iconCls: 'text-[#2563EB]',
  },
}

export default function ToastStack({ toasts, onDismiss }) {
  return (
    <div aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-20 z-50 flex flex-col gap-2 sm:right-5 sm:left-auto sm:w-96">
      <AnimatePresence initial={false}>
        {toasts.map((t) => {
          const meta = STYLES[t.type] || STYLES.info
          const Icon = meta.icon
          return (
            <motion.div
              key={t.id}
              initial={{ opacity: 0, y: -12, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, x: 24, scale: 0.96 }}
              transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
              className={`pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 shadow-lg shadow-[#11594F]/8 ${meta.wrap}`}
            >
              <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${meta.iconCls}`} />
              <div className="min-w-0 flex-1 text-sm">
                {t.title && <div className="font-semibold text-[#152B2A]">{t.title}</div>}
                {t.message && <div className="mt-0.5 text-xs leading-relaxed text-[#728582]">{t.message}</div>}
              </div>
              <button
                type="button"
                aria-label="Đóng thông báo"
                onClick={() => onDismiss(t.id)}
                className="rounded-md p-1 text-[#728582] transition hover:bg-[#F0F6F4] hover:text-[#152B2A]"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}
