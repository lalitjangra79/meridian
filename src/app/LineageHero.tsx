import { lazy, Suspense, useCallback, useState } from 'react'

import type { Theme } from '../lib/theme'
import { useReducedMotion } from '../lib/useReducedMotion'

const LineageCanvas = lazy(() => import('./hero/LineageCanvas'))

function StaticFallback({ theme }: { theme: Theme }) {
  return (
    <img
      src={`/hero/lineage-${theme}.svg`}
      alt="Thin meridian lines and nodes converging on one decision point."
      width={800}
      height={600}
      className="absolute inset-0 size-full object-cover"
    />
  )
}

/**
 * The signature hero. The shader is a lazy chunk; a static SVG of the same
 * idea is the committed fallback for reduced motion, WebGL failure or a slow
 * chunk. The shader never carries text, so contrast stays on the paper below.
 */
export function LineageHero({ theme }: { theme: Theme }) {
  const reduce = useReducedMotion()
  const [failed, setFailed] = useState(false)
  const onFail = useCallback(() => setFailed(true), [])

  if (reduce || failed) return <StaticFallback theme={theme} />

  return (
    <Suspense fallback={<StaticFallback theme={theme} />}>
      <LineageCanvas onFail={onFail} />
    </Suspense>
  )
}
