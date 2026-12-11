import gsap from 'gsap'
import { CustomEase } from 'gsap/CustomEase'
import { Flip } from 'gsap/Flip'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { SplitText } from 'gsap/SplitText'
import type Lenis from 'lenis'

/*
  One place for every motion value. Components import these; no magic numbers.

  expo  — entrances: fast to move, slow to settle.
  soft  — swaps and wipes: less overshoot, reads as a page change.
*/
export const eases = {
  expo: '0.16,1,0.3,1',
  soft: '0.45,0,0.15,1',
} as const

export const dur = {
  fast: 0.2,
  base: 0.4,
  slow: 0.6,
  reveal: 1.1,
  wipe: 0.6,
  draw: 0.9,
} as const

const reduceQuery = '(prefers-reduced-motion: reduce)'

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia(reduceQuery).matches
}

let registered = false

/** Register GSAP plugins and easings once, before any timeline runs. */
export function registerMotion() {
  if (registered || typeof window === 'undefined') return
  gsap.registerPlugin(ScrollTrigger, Flip, SplitText, CustomEase)
  CustomEase.create('expo', eases.expo)
  CustomEase.create('soft', eases.soft)
  gsap.defaults({ ease: 'expo', duration: dur.base })
  gsap.ticker.lagSmoothing(0)
  registered = true
}

/* The Lenis instance is shared by the provider and scrollToTop(). */
let activeLenis: Lenis | null = null

export function setActiveLenis(lenis: Lenis | null) {
  activeLenis = lenis
}

/** Route changes jump to the top, through Lenis when it is running. */
export function scrollToTop() {
  if (activeLenis) activeLenis.scrollTo(0, { immediate: true })
  else window.scrollTo(0, 0)
}

export { gsap, ScrollTrigger, Flip, SplitText }
