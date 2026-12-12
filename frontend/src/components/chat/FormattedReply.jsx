export default function FormattedReply({ text, stripAsciiChart = false }) {
  if (!text) return null
  const blocks = String(text).split(/(```[\s\S]*?```)/g)
  return (
    <div className="space-y-1.5 text-sm leading-relaxed text-[#152B2A]">
      {blocks.map((block, bIdx) => {
        if (block.startsWith('```') && block.endsWith('```')) {
          const code = block.replace(/^```[^\n]*\n?/, '').replace(/\n?```$/, '')
          if (stripAsciiChart && /[█▓▒░▇▆▅▄▃▂]/.test(code)) {
            return null
          }
          return (
            <pre
              key={bIdx}
              className="font-mono-tech overflow-x-auto rounded-xl border border-[#D6E2DF] bg-[#F0F6F4]/75 p-3 text-xs leading-relaxed text-[#152B2A]"
            >
              {code}
            </pre>
          )
        }
        if (!block.trim()) return null
        const tokens = block.split(/(\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`]+`)/g)
        return (
          <div key={bIdx} className="whitespace-pre-wrap">
            {tokens.map((tok, i) => {
              if (tok.startsWith('**') && tok.endsWith('**')) {
                return (
                  <strong key={i} className="font-bold text-[#11594F]">
                    {tok.slice(2, -2)}
                  </strong>
                )
              }
              if (tok.startsWith('*') && tok.endsWith('*') && tok.length > 2) {
                return (
                  <em key={i} className="italic text-[#475569]">
                    {tok.slice(1, -1)}
                  </em>
                )
              }
              if (tok.startsWith('`') && tok.endsWith('`')) {
                return (
                  <code
                    key={i}
                    className="font-mono-tech rounded bg-[#F0F6F4] px-1.5 py-0.5 text-xs font-semibold text-[#11594F]"
                  >
                    {tok.slice(1, -1)}
                  </code>
                )
              }
              return <span key={i}>{tok}</span>
            })}
          </div>
        )
      })}
    </div>
  )
}
