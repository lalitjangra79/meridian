import type { SVGProps } from 'react'

export type Area = 'registry' | 'training' | 'data' | 'autonomy' | 'ledger'
export type Status = 'allowed' | 'review' | 'blocked'

const areas: Record<Area, string> = {
  // Stacked plates: the registry.
  registry: 'M3 7.5 12 3l9 4.5-9 4.5-9-4.5Zm0 4.5 9 4.5 9-4.5M3 16.5 12 21l9-4.5',
  // A training curve with an endpoint.
  training: 'M3 18.5c3.2 0 4.6-9 8-9s4.4 5.5 8 5.5M18.5 13.5v4h4',
  // Data cylinder.
  data: 'M4 6.5c0-1.6 3.6-2.8 8-2.8s8 1.2 8 2.8-3.6 2.8-8 2.8-8-1.2-8-2.8Zm0 0v11c0 1.6 3.6 2.8 8 2.8s8-1.2 8-2.8v-11M4 12c0 1.6 3.6 2.8 8 2.8s8-1.2 8-2.8',
  // Autonomy: a dial inside a boundary.
  autonomy: 'M12 3a9 9 0 1 0 9 9M12 12l4.5-4.5M12 12v.01M7 19.5A9 9 0 0 0 12 21',
  // The ledger.
  ledger: 'M5 4h14v16H5zM8.5 9h7M8.5 13h7M8.5 17h4',
}

const statuses: Record<Status, string> = {
  allowed: 'm4.5 12.5 5 5 10-11',
  review: 'M12 7v5l3.5 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
  blocked: 'M12 3 3 20h18L12 3ZM12 9v5M12 17v.5',
}

type IconProps = SVGProps<SVGSVGElement> & { area?: Area; status?: Status; label?: string }

/** Stroke-only icons, drawn with currentColor. Decorative by default. */
export function AreaIcon({ area, status, label, ...rest }: IconProps) {
  const d = area ? areas[area] : status ? statuses[status] : ''
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      {...rest}
    >
      <path d={d} />
    </svg>
  )
}
