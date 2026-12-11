import { Activity, Moon, Sun } from 'lucide-react'

import { Link } from '../components/Link'
import { Pill } from '../components/Pill'
import { Tag } from '../components/Tag'
import { copy } from '../data'
import type { Theme } from '../lib/theme'

type HeaderProps = {
  models: number
  agents: number
  theme: Theme
  onToggleTheme: () => void
}

/**
 * The masthead: a printed title page rather than a dashboard bar.
 * Display type carries the identity; the estate's live counts sit beside it.
 */
export function Header({ models, agents, theme, onToggleTheme }: HeaderProps) {
  return (
    <header className="animate-rise">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-line pb-3">
        <Tag tone="ok" pulse>
          Platform live
        </Tag>
        <span className="caps text-faint">22 Nov ’26 · 09:58 UTC</span>
      </div>

      <div className="grid gap-10 pt-9 pb-12 sm:pt-12 sm:pb-16 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] lg:items-end lg:gap-16">
        <div>
          <p className="hand text-[15px] leading-none text-muted">The control plane, in one place.</p>
          <h1 className="display mt-6 text-[clamp(52px,8.4vw,116px)]">
            <Link to="/" className="inline-flex items-baseline gap-4">
              <Activity className="size-[0.34em] -translate-y-[0.42em]" strokeWidth={1.5} aria-hidden="true" />
              {copy.title}
            </Link>
          </h1>
          <p className="mt-7 max-w-[54ch] text-[15.5px] leading-[1.7] text-muted">
            {copy.tagline}. {copy.lede}
          </p>

          <dl className="mt-9 flex flex-wrap items-baseline gap-x-12 gap-y-5 border-t border-line pt-5">
            <div className="flex items-baseline gap-3">
              <dd className="tnum font-serif text-[26px] leading-none tracking-[-0.02em]">{models}</dd>
              <dt className="caps pb-0.5 text-muted">Models live</dt>
            </div>
            <div className="flex items-baseline gap-3">
              <dd className="tnum font-serif text-[26px] leading-none tracking-[-0.02em]">{agents}</dd>
              <dt className="caps pb-0.5 text-muted">Agents running</dt>
            </div>
            <div className="flex items-baseline gap-3">
              <dd className="tnum font-serif text-[26px] leading-none tracking-[-0.02em]">06</dd>
              <dt className="caps pb-0.5 text-muted">Views</dt>
            </div>
            <Pill variant="ghost" size="sm" onClick={onToggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`} icon={theme === 'dark' ? <Sun strokeWidth={1.75} /> : <Moon strokeWidth={1.75} />} className="ml-auto">
              {theme === 'dark' ? 'Light' : 'Dark'}
            </Pill>
          </dl>
        </div>

        <figure className="m-0">
          <img
            src="/img/hero.jpg"
            alt="Abstract composition of the Meridian estate: geometric blocks, a grid fragment and a single blue accent."
            width={1184}
            height={880}
            className="media-in aspect-[4/3] w-full border border-line object-cover"
          />
          <figcaption className="hand mt-2 animate-fade text-[13px] text-muted [animation-delay:300ms]">Fig. 01 — twelve models, eight agents, one ledger.</figcaption>
        </figure>
      </div>
    </header>
  )
}
