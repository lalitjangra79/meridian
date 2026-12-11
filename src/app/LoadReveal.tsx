import { useEffect } from 'react'

import { dur, gsap, prefersReducedMotion } from '../lib/motion'

/**
 * The only load animation: the masthead uncovers from a clip mask, then the
 * running head arrives. One orchestrated moment, no stagger over every block.
 */
export function LoadReveal() {
  useEffect(() => {
    if (prefersReducedMotion()) return
    const title = document.querySelector<HTMLElement>('[data-masthead]')
    const nav = document.querySelector<HTMLElement>('[data-running-head]')
    if (!title) return
    const tl = gsap.timeline({ defaults: { ease: 'expo' } })
    tl.fromTo(
      title,
      { clipPath: 'inset(100% 0% 0% 0%)', yPercent: 22 },
      { clipPath: 'inset(0% 0% 0% 0%)', yPercent: 0, duration: dur.reveal },
      0,
    )
    if (nav) tl.fromTo(nav, { opacity: 0, y: -8 }, { opacity: 1, y: 0, duration: dur.slow }, 0.45)
    return () => {
      tl.kill()
      gsap.set([title, nav].filter(Boolean), { clearProps: 'opacity,transform,clipPath' })
    }
  }, [])

  return null
}
