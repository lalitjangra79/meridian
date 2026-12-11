import { useEffect, useRef } from 'react'

import { AreaIcon } from '../components/AreaIcon'
import { Panel } from '../components/Panel'
import { Tag } from '../components/Tag'
import { datasetById, modelById } from '../data'
import { cx } from '../lib/cx'
import { dur, gsap, prefersReducedMotion } from '../lib/motion'
import { percent } from '../lib/format'

/*
  Governed data, drawn: source → policy gate → model. The three paths are real
  rows from the seed estate. A blocked path stops at the gate: the model is in
  shadow, or drift is over the review band, or the source fails its contract.
*/

const PATHS = [
  { dataset: 'ds-crm', model: 'mdl-churn' },
  { dataset: 'ds-supplier', model: 'mdl-supplier' },
  { dataset: 'ds-pricing', model: 'mdl-pricing' },
]

export function LineageFlow() {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = host.current
    if (!el || prefersReducedMotion()) return
    const paths = [...el.querySelectorAll<SVGPathElement>('[data-lineage-path]')]
    const ctx = gsap.context(() => {
      gsap.fromTo(
        paths,
        { strokeDashoffset: 1 },
        {
          strokeDashoffset: 0,
          duration: dur.draw,
          ease: 'soft',
          stagger: 0.12,
          scrollTrigger: { trigger: el, start: 'top 85%', once: true },
          immediateRender: false,
        },
      )
    }, el)
    return () => ctx.revert()
  }, [])

  return (
    <Panel id="lineage" title="Lineage" meta="Sample estate · 3 paths">
      <p className="mt-4 max-w-[70ch] text-[13px] leading-relaxed text-muted">
        Source → policy gate → model. A blocked path stops at the gate; the model never sees the data. All three paths come
        from the seeded estate on this page.
      </p>
      <div ref={host} className="mt-5 border-t border-line">
        <ul className="divide-y divide-line">
          {PATHS.map(({ dataset: datasetId, model: modelId }) => {
            const dataset = datasetById(datasetId)
            const model = modelById(modelId)
            if (!dataset || !model) return null
            const blocked =
              model.stage !== 'Production' ? `Model is in ${model.stage.toLowerCase()}` : model.drift >= 0.2 ? `Drift ${percent(model.drift)} is over the 0.20 review band` : dataset.quality < 80 ? `Source quality ${dataset.quality} is under the contract floor` : null

            return (
              <li key={model.id} className="grid grid-cols-[minmax(0,1fr)_18px_96px_18px_minmax(0,1fr)] items-center gap-2 py-5 sm:grid-cols-[minmax(0,1fr)_40px_150px_40px_minmax(0,1fr)] sm:gap-4">
                <div className="min-w-0">
                  <p className="text-[12.5px] leading-snug break-words sm:text-[13.5px]">{dataset.name}</p>
                  <p className="caps mt-1 text-[8px] leading-relaxed tracking-[0.14em] text-muted sm:text-[9px] sm:tracking-[0.16em]">
                    {dataset.source} · Q{dataset.quality}
                  </p>
                </div>

                <svg aria-hidden="true" className="h-2 w-full text-muted" viewBox="0 0 40 8" preserveAspectRatio="none">
                  <path
                    data-lineage-path
                    d="M0 4 H40"
                    pathLength={1}
                    strokeDasharray="1"
                    fill="none"
                    stroke="currentColor"
                    strokeOpacity={0.7}
                    strokeWidth={1.2}
                    vectorEffect="non-scaling-stroke"
                  />
                </svg>

                <div className="relative z-10 flex w-full flex-col items-center border border-line bg-panel px-1.5 py-1.5">
                  <span className="caps flex items-center gap-1 text-[8px] tracking-[0.12em] text-muted sm:gap-1.5 sm:text-[9px] sm:tracking-[0.16em]">
                    <AreaIcon area="data" status={blocked ? 'blocked' : 'allowed'} className={cx('size-3', blocked && 'text-risk')} />
                    Policy gate
                  </span>
                  <span className={cx('caps mt-0.5 text-center text-[7.5px] tracking-[0.1em] sm:text-[8.5px] sm:tracking-[0.14em]', blocked ? 'text-risk' : 'text-fg')}>
                    {blocked ? 'Blocked at policy' : 'Contract met'}
                  </span>
                </div>

                <svg aria-hidden="true" className="h-2 w-full" viewBox="0 0 40 8" preserveAspectRatio="none">
                  {blocked ? (
                    <path d="M0 4 H12" stroke="var(--risk)" strokeWidth={1.2} strokeDasharray="2 3" vectorEffect="non-scaling-stroke" />
                  ) : (
                    <path
                      data-lineage-path
                      d="M0 4 H40"
                      pathLength={1}
                      strokeDasharray="1"
                      fill="none"
                      stroke="currentColor"
                      strokeOpacity={0.7}
                      strokeWidth={1.2}
                      vectorEffect="non-scaling-stroke"
                    />
                  )}
                </svg>

                <div className="min-w-0 text-right">
                  <p className="text-[12.5px] leading-snug break-words sm:text-[13.5px]">{model.name}</p>
                  <p className="caps mt-1 flex items-center justify-end gap-1.5 text-[8px] tracking-[0.14em] text-muted sm:text-[9px] sm:tracking-[0.16em]">
                    {model.stage}
                    <AreaIcon status={blocked ? 'blocked' : 'allowed'} className={cx('size-3', blocked ? 'text-risk' : 'text-muted')} />
                  </p>
                </div>

                <div className="col-span-5 flex items-start justify-between gap-3 border-t border-line-soft pt-2.5">
                  <p className="text-[12px] leading-relaxed text-muted">
                    {blocked ?? 'Source contract met; the model can read this product.'}
                  </p>
                  <Tag tone={blocked ? 'risk' : 'ok'} dot={false} className={cx('shrink-0', blocked ? 'text-risk' : 'text-fg')}>
                    <AreaIcon status={blocked ? 'blocked' : 'allowed'} className="size-3" />
                    {blocked ? 'Blocked' : 'Allowed'}
                  </Tag>
                </div>
              </li>
            )
          })}
        </ul>
      </div>
    </Panel>
  )
}
