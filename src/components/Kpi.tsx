import type { ReactNode } from 'react'

import { cx } from '../lib/cx'
import { useTween } from '../lib/useTween'

type KpiProps = {
  label: string
  value: number
  format: (n: number) => string
  note: ReactNode
  /** Red-brown note (the change is bad news). */
  alert?: boolean
  delay?: number
  /** "lg" is the overview strip; "sm" is for page summaries. */
  size?: 'lg' | 'sm'
  className?: string
}

/** One cell of the KPI strip: tracked label, serif numeral, delta note. */
export function Kpi({ label, value, format, note, alert, delay = 0, size = 'lg', className }: KpiProps) {
  const shown = useTween(value, 900)
  const sm = size === 'sm'
  return (
    <div
      className={cx('flex animate-rise flex-col items-start justify-end px-0 text-left', sm ? 'py-6' : 'py-7 sm:py-8', className)}
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="caps text-balance text-muted">{label}</div>
      <div className={cx('tnum font-serif leading-[0.95] font-normal tracking-[-0.035em]', sm ? 'mt-3 text-[32px] sm:text-[38px]' : 'mt-4 text-[38px] sm:text-[52px]')}>
        {format(shown)}
      </div>
      <div className={cx('tnum mt-3 text-[12.5px] leading-snug', alert ? 'text-risk' : 'text-muted')}>{note}</div>
    </div>
  )
}
