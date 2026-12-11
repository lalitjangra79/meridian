import { useEffect, useRef } from 'react'

import { usePath } from '../lib/router'
import { dur, gsap, prefersReducedMotion } from '../lib/motion'

/**
 * Route change: paper covers the frame at once, then leaves downward in 0.6 s.
 * Pointer-events stay off, so the page is usable the whole time. Focus and the
 * announcement are handled in the shell.
 */
export function RouteWipe() {
  const path = usePath()
  const wipe = useRef<HTMLDivElement>(null)
  const first = useRef(true)

  useEffect(() => {
    if (first.current) {
      first.current = false
      return
    }
    const el = wipe.current
    if (!el || prefersReducedMotion()) return
    const tl = gsap.timeline()
    tl.set(el, { autoAlpha: 1, yPercent: 0 })
      .to(el, { yPercent: 100, duration: dur.wipe, ease: 'soft' })
      .set(el, { autoAlpha: 0 })
    return () => {
      tl.kill()
    }
  }, [path])

  return (
    <div
      ref={wipe}
      aria-hidden="true"
      className="pointer-events-none invisible fixed inset-0 z-[65] bg-paper"
    >
      <span className="absolute inset-x-0 bottom-0 h-px bg-rule/70" />
    </div>
  )
}
