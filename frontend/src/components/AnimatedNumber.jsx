import { useEffect, useState } from 'react'

export default function AnimatedNumber({ value, formatter = (v) => String(Math.round(v)) }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    const target = Number(value) || 0
    const start = display
    const duration = 500
    const t0 = performance.now()
    let raf = 0
    const tick = (now) => {
      const progress = Math.min(1, (now - t0) / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplay(start + (target - start) * eased)
      if (progress < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [value])
  return <>{formatter(display)}</>
}
