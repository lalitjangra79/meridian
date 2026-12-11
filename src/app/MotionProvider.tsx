import { useEffect, type ReactNode } from 'react'

import Lenis from 'lenis'
import 'lenis/dist/lenis.css'

import { gsap, prefersReducedMotion, registerMotion, ScrollTrigger, setActiveLenis } from '../lib/motion'

/**
 * One motion provider: GSAP plugins, Lenis smooth scroll and one ticker.
 * Lenis drives window scroll only; anything marked `data-lenis-prevent`
 * (drawers, wide tables) keeps native scrolling.
 */
export function MotionProvider({ children }: { children: ReactNode }) {
  useEffect(() => {
    registerMotion()
    if (prefersReducedMotion()) {
      ScrollTrigger.refresh()
      return
    }

    const lenis = new Lenis({
      duration: 1.05,
      smoothWheel: true,
      prevent: (node) => !!node.closest?.('[data-lenis-prevent]'),
    })
    setActiveLenis(lenis)
    lenis.on('scroll', ScrollTrigger.update)

    const tick = (time: number) => {
      if (document.visibilityState === 'visible') lenis.raf(time * 1000)
    }
    gsap.ticker.add(tick)

    return () => {
      gsap.ticker.remove(tick)
      lenis.destroy()
      setActiveLenis(null)
    }
  }, [])

  return <>{children}</>
}
