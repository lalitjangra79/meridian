import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'

import { X } from 'lucide-react'

import { cx } from '../lib/cx'
import { gsap } from '../lib/motion'
import { useReducedMotion } from '../lib/useReducedMotion'

type OverlayProps = {
  open: boolean
  onClose: () => void
  label: string
  children: ReactNode
  /** "modal" centres a card; "drawer" slides a sheet in from the right. */
  kind: 'modal' | 'drawer'
  className?: string
}

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'

/** Shared modal / drawer: scrim, Escape to close, focus trapped inside, then restored. */
export function Overlay({ open, onClose, label, children, kind, className }: OverlayProps) {
  const reduce = useReducedMotion()
  const panelRef = useRef<HTMLDivElement>(null)
  const scrimRef = useRef<HTMLDivElement>(null)
  const [mounted, setMounted] = useState(open)

  // Mount before the enter animation so the panel exists when it starts.
  useEffect(() => {
    if (open) setMounted(true)
  }, [open])

  useLayoutEffect(() => {
    if (!open || !mounted) return
    const panel = panelRef.current
    const scrim = scrimRef.current
    if (!panel || !scrim || reduce) return
    const tl = gsap.timeline()
    tl.fromTo(scrim, { opacity: 0 }, { opacity: 1, duration: 0.3, ease: 'power2.out' }, 0)
    if (kind === 'drawer') tl.fromTo(panel, { x: 36, opacity: 0 }, { x: 0, opacity: 1, duration: 0.42, ease: 'power3.out' }, 0)
    else tl.fromTo(panel, { y: 14, scale: 0.985, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: 0.5, ease: 'expo.out' }, 0)
    return () => {
      tl.kill()
    }
  }, [open, mounted, reduce, kind])

  // Keep the panel mounted for the exit animation, then remove it.
  useEffect(() => {
    if (open || !mounted) return
    const panel = panelRef.current
    const scrim = scrimRef.current
    if (!panel || !scrim || reduce) {
      setMounted(false)
      return
    }
    const tl = gsap.timeline({ onComplete: () => setMounted(false) })
    tl.to(scrim, { opacity: 0, duration: 0.2, ease: 'power1.in' }, 0)
    tl.to(panel, kind === 'drawer' ? { x: 24, opacity: 0, duration: 0.2, ease: 'power1.in' } : { y: 8, opacity: 0, duration: 0.18, ease: 'power1.in' }, 0)
    return () => {
      tl.kill()
    }
  }, [open, mounted, reduce, kind])

  useEffect(() => {
    if (!open) return
    const previous = document.activeElement as HTMLElement | null
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose()
        return
      }
      if (e.key !== 'Tab' || !panelRef.current) return
      const items = [...panelRef.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((el) => el.offsetParent !== null)
      if (items.length === 0) return
      const first = items[0]!
      const last = items[items.length - 1]!
      const active = document.activeElement
      if (e.shiftKey && (active === first || active === panelRef.current)) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && (active === last || !panelRef.current.contains(active))) {
        e.preventDefault()
        first.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    const t = window.setTimeout(() => panelRef.current?.focus(), 30)
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      window.clearTimeout(t)
      document.body.style.overflow = overflow
      previous?.focus?.()
    }
  }, [open, onClose])

  if (!open && !mounted) return null

  return (
    <div className={cx('fixed inset-0 z-50 flex', kind === 'drawer' ? 'justify-end' : 'items-center justify-center p-4')}>
      <div ref={scrimRef} className="absolute inset-0 bg-scrim backdrop-blur-[2px]" onClick={onClose} />
      <div
        ref={panelRef}
        data-lenis-prevent
        role="dialog"
        aria-modal="true"
        aria-label={label}
        tabIndex={-1}
        className={cx(
          'scroll-thin relative flex flex-col overflow-y-auto bg-panel shadow-pop outline-none',
          kind === 'drawer' ? 'h-full w-full max-w-[460px] border-l border-line' : 'max-h-[min(86vh,760px)] w-full max-w-[680px] rounded-panel border border-line',
          className,
        )}
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute top-5 right-5 z-10 grid size-8 max-sm:size-10 max-sm:top-3 max-sm:right-3 cursor-pointer place-items-center rounded-full text-muted transition-colors hover:bg-fg/[0.07] hover:text-fg"
        >
          <X className="size-4" strokeWidth={1.75} />
        </button>
        {children}
      </div>
    </div>
  )
}
