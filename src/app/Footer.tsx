import { Link } from '../components/Link'
import { copy } from '../data'

const link = 'caps inline-flex min-h-10 items-center text-muted transition-colors hover:text-fg sm:min-h-0'

/** Colophon: the sheet's foot, with the study as a sibling document. */
export function Footer({ onOpenShortcuts }: { onOpenShortcuts: () => void }) {
  return (
    <footer className="mx-auto mt-6 flex w-full max-w-[1600px] flex-wrap items-end justify-between gap-x-10 gap-y-6 border-t border-rule px-5 py-8 sm:px-10">
      <div>
        <p className="display text-[clamp(24px,3vw,34px)]">{copy.title}</p>
        <p className="mt-2 max-w-[62ch] text-[13px] leading-relaxed text-muted">
          Synthetic demo estate · today = Nov 22 ’26. Every change is saved in this browser. Figures, ledger and policy are seeded, not live market data.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <a href="/segmentation/" className={link}>
          Segmentation study
        </a>
        <Link to="/models" className={link}>
          Registry
        </Link>
        <Link to="/governance" className={link}>
          Policy
        </Link>
        <button type="button" onClick={onOpenShortcuts} className={`${link} cursor-pointer`}>
          Shortcuts
        </button>
      </div>
    </footer>
  )
}
