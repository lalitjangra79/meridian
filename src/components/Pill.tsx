import type { ComponentPropsWithoutRef, ReactNode } from 'react'

import { cx } from '../lib/cx'
import { Spinner } from './Spinner'

export type PillVariant = 'outline' | 'solid' | 'ghost' | 'danger'
export type PillSize = 'sm' | 'md'

const variants: Record<PillVariant, string> = {
  outline: 'border border-fg/70 text-fg hover:bg-fg hover:text-bg',
  solid: 'border border-fg bg-fg text-bg hover:border-fg/80 hover:bg-fg/85',
  ghost: 'border border-line text-muted hover:border-fg/60 hover:text-fg',
  danger: 'border border-risk/70 text-risk hover:bg-risk hover:text-bg',
}

const sizes: Record<PillSize, string> = {
  sm: 'h-[30px] max-sm:h-10 px-3 gap-1.5 [&_svg]:size-3',
  md: 'h-[34px] max-sm:h-10 px-4 gap-2 [&_svg]:size-3.5',
}

/** Class string for anything square-cut (buttons and links share it). */
export function pillClass(variant: PillVariant = 'outline', size: PillSize = 'md', className?: string) {
  return cx(
    'caps inline-flex shrink-0 cursor-pointer items-center justify-center leading-none whitespace-nowrap select-none',
    'transition-[background-color,color,border-color,opacity,transform] duration-200 active:translate-y-px',
    'disabled:cursor-not-allowed disabled:opacity-45 aria-disabled:opacity-45',
    '[&_svg]:shrink-0',
    sizes[size],
    variants[variant],
    className,
  )
}

type PillProps = ComponentPropsWithoutRef<'button'> & {
  variant?: PillVariant
  size?: PillSize
  icon?: ReactNode
  /** Shows a spinner, disables the button and sets aria-busy. */
  loading?: boolean
}

/** Hairline button with tracked caps: "EXPORT CSV", "LIGHT". */
export function Pill({ variant = 'outline', size = 'md', icon, loading, className, children, disabled, ...rest }: PillProps) {
  return (
    <button type="button" className={pillClass(variant, size, className)} disabled={disabled || loading} aria-busy={loading || undefined} {...rest}>
      {loading ? <Spinner /> : icon}
      <span className="-mr-[0.19em]">{children}</span>
    </button>
  )
}
