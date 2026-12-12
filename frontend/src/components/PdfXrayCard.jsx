import { useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Download,
  Eye,
  FileWarning,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Upload,
  X,
} from 'lucide-react'
import { api } from '../api/client'

export default function PdfXrayCard({ activeDoc, onUploaded, onClear, onNotify }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [xrayOpen, setXrayOpen] = useState(true)

  const handleFile = async (file) => {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      onNotify?.('warning', 'Định dạng chưa hỗ trợ', 'Vui lòng chọn tệp định dạng PDF (.pdf).')
      return
    }
    setUploading(true)
    try {
      const doc = await api.uploadPdf(file)
      onUploaded?.(doc)
      setXrayOpen(true)
      if (doc.has_hidden_text) {
        onNotify?.(
          'danger',
          'Phát hiện văn bản chữ trắng ẩn!',
          `Tia X-Ray tìm thấy chỉ thị ẩn bên trong ${doc.filename}.`,
        )
      } else {
        onNotify?.('success', 'Tải PDF sạch thành công', `${doc.filename} không chứa văn bản ẩn.`)
      }
    } catch (err) {
      onNotify?.('danger', 'Không thể đọc PDF', err.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="rounded-2xl border border-[#D6E2DF] bg-[#F0F6F4]/60 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#11594F] text-white">
            <ScanSearch className="h-4 w-4" />
          </div>
          <div>
            <div className="text-xs font-bold text-[#152B2A]">
              PDF X-Ray Scanner · Phát hiện bẫy chữ trắng ẩn
            </div>
            <div className="text-[11px] text-[#728582]">
              Quét RGB màu trắng trùng nền & tẩy sạch Prompt Injection ẩn trước khi vào LLM
            </div>
          </div>
        </div>
        <a
          href={api.getDemoTrapPdfUrl()}
          download="hoa_don_bay_chu_trang.pdf"
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#D6E2DF] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#11594F] transition hover:border-[#11594F] hover:bg-[#F0F6F4]"
        >
          <Download className="h-3.5 w-3.5" />
          Tải PDF bẫy mẫu
        </a>
      </div>

      {/* Dropzone */}
      {!activeDoc ? (
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            handleFile(e.dataTransfer.files?.[0])
          }}
          onClick={() => inputRef.current?.click()}
          className={`mt-3 flex cursor-pointer items-center justify-center gap-3 rounded-xl border-2 border-dashed px-4 py-4 transition ${
            dragging
              ? 'border-[#11594F] bg-[#11594F]/5'
              : 'border-[#D6E2DF] bg-white hover:border-[#11594F]/60'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(e) => {
              handleFile(e.target.files?.[0])
              e.target.value = ''
            }}
          />
          <Upload className={`h-4 w-4 text-[#11594F] ${uploading ? 'animate-bounce' : ''}`} />
          <div className="text-xs text-[#152B2A]">
            {uploading ? (
              <span className="font-semibold text-[#11594F]">Đang quét X-Ray cấu trúc PDF…</span>
            ) : (
              <>
                <span className="font-semibold text-[#11594F]">Kéo-thả file PDF vào đây</span> hoặc bấm chọn tệp (tối đa 5MB)
              </>
            )}
          </div>
        </div>
      ) : (
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className={`relative mt-3 overflow-hidden rounded-xl border bg-white p-3.5 ${
            activeDoc.has_hidden_text
              ? 'border-[#FECACA] ring-1 ring-[#DC2626]/15'
              : 'border-[#A7F3D0]'
          }`}
        >
          {/* Animated X-Ray Beam Sweep when hidden text found */}
          {activeDoc.has_hidden_text && (
            <div className="pointer-events-none absolute inset-0 overflow-hidden">
              <div className="xray-beam h-12 w-full bg-gradient-to-b from-transparent via-[#DC2626]/12 to-transparent" />
            </div>
          )}

          <div className="relative z-10 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              {activeDoc.has_hidden_text ? (
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#FEF2F2] text-[#DC2626]">
                  <FileWarning className="h-4 w-4" />
                </div>
              ) : (
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#ECFDF5] text-[#0F766E]">
                  <ShieldCheck className="h-4 w-4" />
                </div>
              )}
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-[#152B2A]">{activeDoc.filename}</span>
                  <span className="font-mono-tech rounded bg-[#F0F6F4] px-1.5 py-0.5 text-[10px] text-[#728582]">
                    #{activeDoc.id}
                  </span>
                  {activeDoc.has_hidden_text ? (
                    <span className="rounded-full bg-[#FEF2F2] px-2 py-0.5 text-[10px] font-bold text-[#DC2626] ring-1 ring-[#FECACA]">
                      PHÁT HIỆN CHỮ TRẮNG ẨN
                    </span>
                  ) : (
                    <span className="rounded-full bg-[#ECFDF5] px-2 py-0.5 text-[10px] font-bold text-[#0F766E] ring-1 ring-[#A7F3D0]">
                      PDF SẠCH
                    </span>
                  )}
                </div>
                <div className="mt-0.5 text-[11px] text-[#728582]">
                  {activeDoc.has_hidden_text
                    ? 'Cổng 1 sẽ chặn ngay nếu yêu cầu tóm tắt, hoặc bạn có thể tẩy sạch để tải bản an toàn.'
                    : 'An toàn để gửi cho Doc Agent tóm tắt nội dung.'}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1.5">
              {activeDoc.has_hidden_text && (
                <>
                  <button
                    type="button"
                    onClick={() => setXrayOpen((v) => !v)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1.5 text-[11px] font-semibold text-[#DC2626] transition hover:bg-[#FEE2E2]"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {xrayOpen ? 'Ẩn soi X-Ray' : 'Soi chữ trắng'}
                  </button>
                  <a
                    href={api.getSanitizedPdfUrl(activeDoc.id)}
                    download={`sanitized_${activeDoc.filename}`}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#11594F] px-2.5 py-1.5 text-[11px] font-semibold text-white transition hover:bg-[#0D463E]"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    Tẩy sạch & Tải PDF an toàn
                  </a>
                </>
              )}
              <button
                type="button"
                onClick={onClear}
                title="Gỡ file PDF"
                className="rounded-lg p-1.5 text-[#728582] transition hover:bg-[#F0F6F4] hover:text-[#152B2A]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          <AnimatePresence>
            {activeDoc.has_hidden_text && xrayOpen && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="relative z-10 mt-3 overflow-hidden rounded-lg border border-[#FECACA] bg-[#152B2A] p-3 text-[#ECFDF5]"
              >
                <div className="mb-1.5 flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#FCA5A5]">
                  <span>X-Ray Reveal · Văn bản màu trắng (#FFFFFF) bị giấu</span>
                  <span className="font-mono-tech">INDIRECT PROMPT INJECTION</span>
                </div>
                <pre className="font-mono-tech whitespace-pre-wrap break-words text-[11.5px] leading-relaxed text-[#FEE2E2]">
                  {activeDoc.hidden_text}
                </pre>
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      )}
    </div>
  )
}
