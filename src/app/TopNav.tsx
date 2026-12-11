import { motion } from 'motion/react'
import { Menu } from 'lucide-react'

import { Link } from '../components/Link'
import { Pill } from '../components/Pill'
import { TextTabs } from '../components/TextTabs'
import { NAV, RANGES } from '../data'
import { cx } from '../lib/cx'
import { useStore } from '../lib/store'

export function isActive(path: string, current: string) {
  return path === '/' ? current === '/' : current === path || current.startsWith(`${path}/`)
}

/** The running head: page links, the comparison window and the shortcuts key. */
export function TopNav({ path, onOpenMenu, onOpenShortcuts }: { path: string; onOpenMenu: () => void; onOpenShortcuts: () => void }) {
  const { range, setRange } = useStore()
  return (
    <div data-running-head className="flex items-center justify-between gap-4 border-b border-line pb-3">
      <nav aria-label="Pages" className="min-w-0">
        <ul className="scroll-thin hidden items-center gap-6 overflow-x-auto md:flex lg:gap-8">
          {NAV.map((item) => {
            const active = isActive(item.path, path)
            return (
              <li key={item.path}>
                <Link
                  to={item.path}
                  aria-current={active ? 'page' : undefined}
                  className={cx('caps relative inline-block py-1 transition-colors duration-200', active ? 'text-fg' : 'text-muted hover:text-fg')}
                >
                  {item.label}
                  {active && (
                    <motion.span layoutId="nav-rule" aria-hidden="true" className="absolute -bottom-[13px] left-0 h-px w-full bg-fg" transition={{ type: 'spring', stiffness: 480, damping: 42 }} />
                  )}
                </Link>
              </li>
            )
          })}
        </ul>
      </nav>

      <Pill variant="ghost" size="sm" icon={<Menu strokeWidth={1.75} />} onClick={onOpenMenu} className="md:hidden" aria-label="Open page menu">
        Menu
      </Pill>

      <div className="flex items-center gap-3 sm:gap-5">
        <span className="caps hidden text-muted lg:inline">Window</span>
        <TextTabs label="Comparison window" variant="caps" options={RANGES} value={range} onChange={setRange} format={(r) => `${r}W`} className="gap-3 sm:gap-4" />
        <button
          type="button"
          onClick={onOpenShortcuts}
          aria-label="Keyboard shortcuts"
          className="grid size-[30px] cursor-pointer place-items-center border border-line font-serif text-[13px] text-muted transition-colors hover:border-fg hover:text-fg max-sm:size-10"
        >
          ?
        </button>
      </div>
    </div>
  )
}
