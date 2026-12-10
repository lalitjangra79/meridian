import type { ReactNode } from 'react'

import { cx } from '../lib/cx'

/** Page opening: an eyebrow, a display title, a lede and the page's actions. */
export function PageHeader({ eyebrow, title, lede, actions, className }: { eyebrow?: ReactNode; title: ReactNode; lede?: ReactNode; actions?: ReactNode; className?: string }) {
  return (
    <div className={cx('flex animate-rise flex-wrap items-end justify-between gap-x-10 gap-y-5 border-b border-rule pb-7', className)}>
      <div className="min-w-0">
        {eyebrow && <div className="caps mb-4 text-muted">{eyebrow}</div>}
        <h2 tabIndex={-1} data-page-title className="display text-[clamp(34px,5.2vw,62px)] outline-none">
          {title}
        </h2>
        {lede && <p className="mt-4 max-w-[64ch] text-[15px] leading-[1.7] text-muted">{lede}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  )
}
