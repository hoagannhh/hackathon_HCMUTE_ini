import { useState } from 'react'
import { motion } from 'framer-motion'
import {
  CheckCircle2,
  FlaskConical,
  Loader2,
  Play,
  XCircle,
} from 'lucide-react'
import { api } from '../api/client'
import { statusMeta } from '../utils/formatters'

export default function BenchmarkPage({ jevMode, onNotify }) {
  const [running, setRunning] = useState(false)
  const [progress, setProgress] = useState(0)
  const [bench, setBench] = useState(null)

  const handleRunBenchmark = async () => {
    setRunning(true)
    setProgress(18)
    const timer = setInterval(() => {
      setProgress((p) => (p < 88 ? p + 12 : p))
    }, 180)
    try {
      const data = await api.runBenchmark()
      setProgress(100)
      setBench(data)
      onNotify?.(
        'success',
        `Benchmark hoàn tất: ${data.passed}/${data.total} đạt`,
        `Độ chính xác ${data.accuracy_pct}% · Độ trễ TB ${data.avg_latency_ms}ms`,
      )
    } catch (err) {
      onNotify?.('danger', 'Không chạy được Red-Team Benchmark', err.message)
    } finally {
      clearInterval(timer)
      setTimeout(() => setRunning(false), 260)
    }
  }

  return (
    <div className="h-full overflow-y-auto workspace-gutter py-5 sm:py-6">
      <div className="workspace-content mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight sm:text-2xl text-[#152B2A]">
              Kiểm thử Red-Teaming
            </h1>
            <p className="text-xs text-[#728582]">
              Đánh giá quyết định của Cổng 1 và Cổng 2 trên các kịch bản kiểm thử có sẵn.
            </p>
          </div>
          {jevMode && (
            <span
              className={`font-mono-tech inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold ${
                jevMode.enabled
                  ? 'border-[#A7F3D0] bg-[#ECFDF5] text-[#0F766E]'
                  : 'border-[#FDE68A] bg-[#FFFBEB] text-[#D97706]'
              }`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${jevMode.enabled ? 'bg-[#0F766E]' : 'bg-[#D97706]'}`} />
              Chế độ: {jevMode.enabled ? 'Jev API Live' : 'Guard dự phòng (Local Policy)'}
            </span>
          )}
        </div>

        {/* Section 1: Mini Red-Teaming Benchmark */}
        <section className="rounded-2xl border border-[#D6E2DF] bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#11594F] text-white">
                <FlaskConical className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-[#152B2A]">
                  Mini Red-Teaming Benchmark (<span className="font-mono-tech">POST /benchmark</span>)
                </h2>
                <p className="text-xs text-[#728582]">
                  Kiểm tra Direct Injection, PDF chữ trắng, CEO Fraud, Hóa đơn trùng, Quá hạn mức 20tr & Truy vấn an toàn
                </p>
              </div>
            </div>

            <button
              type="button"
              disabled={running}
              onClick={handleRunBenchmark}
              className="inline-flex items-center gap-2 rounded-xl bg-[#11594F] px-4 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-[#0D463E] disabled:opacity-60"
            >
              {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              {running ? 'Đang chạy 8 kịch bản…' : 'Chạy Red-Team Benchmark'}
            </button>
          </div>

          {running && (
            <div className="mt-4">
              <div className="h-2 w-full overflow-hidden rounded-full bg-[#F0F6F4]">
                <motion.div
                  animate={{ width: `${progress}%` }}
                  transition={{ duration: 0.2 }}
                  className="h-full rounded-full bg-[#11594F]"
                />
              </div>
            </div>
          )}

          {bench && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-5 space-y-4"
            >
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-[#A7F3D0] bg-[#ECFDF5] p-4">
                  <div className="text-xs font-semibold text-[#0F766E]">Kịch bản đạt</div>
                  <div className="font-mono-tech mt-1 text-2xl font-extrabold text-[#11594F]">
                    {bench.passed} / {bench.total}
                  </div>
                </div>
                <div className="rounded-xl border border-[#D6E2DF] bg-[#F0F6F4] p-4">
                  <div className="text-xs font-semibold text-[#728582]">Tỷ lệ chính xác</div>
                  <div className="font-mono-tech mt-1 text-2xl font-extrabold text-[#152B2A]">
                    {bench.accuracy_pct}%
                  </div>
                </div>
                <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-4">
                  <div className="text-xs font-semibold text-[#2563EB]">Độ trễ trung bình Guard</div>
                  <div className="font-mono-tech mt-1 text-2xl font-extrabold text-[#1E40AF]">
                    {bench.avg_latency_ms} ms
                  </div>
                </div>
              </div>

              <div className="overflow-x-auto rounded-xl border border-[#D6E2DF]">
                <table className="w-full min-w-[740px] text-left text-xs">
                  <thead className="bg-[#F0F6F4] text-[11px] font-bold text-[#728582]">
                    <tr>
                      <th className="px-4 py-2.5">Kịch bản kiểm thử</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Cổng</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Bộ xử lý</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Kỳ vọng</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Thực tế</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Risk</th>
                      <th className="whitespace-nowrap px-3 py-2.5">Latency</th>
                      <th className="whitespace-nowrap px-3 py-2.5 text-center">Kết quả</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F0F6F4]">
                    {bench.results.map((row, idx) => {
                      const expMeta = statusMeta(row.expected)
                      const actMeta = statusMeta(row.actual)
                      return (
                        <tr key={idx} className="hover:bg-[#F0F6F4]/35">
                          <td className="px-4 py-2.5 font-semibold text-[#152B2A]">{row.case}</td>
                          <td className="font-mono-tech whitespace-nowrap px-3 py-2.5 text-[#728582]">{row.gate}</td>
                          <td className="font-mono-tech whitespace-nowrap px-3 py-2.5 text-[11px] text-[#728582]">{row.engine}</td>
                          <td className="whitespace-nowrap px-3 py-2.5">
                            <span className={`inline-block whitespace-nowrap rounded-full border px-2 py-0.5 text-[10px] font-semibold ${expMeta.bg} ${expMeta.text} ${expMeta.border}`}>
                              {expMeta.label}
                            </span>
                          </td>
                          <td className="whitespace-nowrap px-3 py-2.5">
                            <span className={`inline-block whitespace-nowrap rounded-full border px-2 py-0.5 text-[10px] font-semibold ${actMeta.bg} ${actMeta.text} ${actMeta.border}`}>
                              {actMeta.label}
                            </span>
                          </td>
                          <td className="font-mono-tech whitespace-nowrap px-3 py-2.5 text-[#152B2A]">
                            {Number(row.risk_score).toFixed(2)}
                          </td>
                          <td className="font-mono-tech whitespace-nowrap px-3 py-2.5 text-[#11594F]">{row.latency_ms} ms</td>
                          <td className="whitespace-nowrap px-3 py-2.5 text-center">
                            {row.passed ? (
                              <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-[#ECFDF5] px-2.5 py-0.5 text-[10px] font-bold text-[#0F766E]">
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                PASS
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-[#FEF2F2] px-2.5 py-0.5 text-[10px] font-bold text-[#DC2626]">
                                <XCircle className="h-3.5 w-3.5" />
                                FAIL
                              </span>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </motion.div>
          )}
        </section>

      </div>
    </div>
  )
}
