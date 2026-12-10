import type { ReactNode } from 'react'

import { cx } from '../lib/cx'

type PanelProps = {
  title: ReactNode
  /** Small caps line on the right of the title (counts, dates). */
  meta?: ReactNode
  /** Controls next to the title (pills, inputs). */
  actions?: ReactNode
  id?: string
  className?: string
  children: ReactNode
}

/** A printed section: hairline frame, serif heading, tracked meta. */
export function Panel({ title, meta, actions, id, className, children }: PanelProps) {
  const titleId = id ? `${id}-title` : undefined
  return (
    <section
      aria-labelledby={titleId}
      className={cx('group/panel min-w-0 border border-line bg-panel/65 px-5 pt-7 pb-5 transition-colors duration-300 hover:border-fg/35 sm:px-8 sm:pt-9 sm:pb-7', className)}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-2 border-b border-line-soft pb-4">
        <h2 id={titleId} className="font-serif text-[22px] leading-tight font-normal tracking-[-0.015em] sm:text-[25px]">
          {title}
        </h2>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          {meta && <span className="caps tnum text-muted">{meta}</span>}
          {actions}
        </div>
      </div>
      {children}
    </section>
  )
}
