import { useEffect, useMemo, useRef, useState } from 'react'

import { Check, ChevronDown } from 'lucide-react'

import { Panel } from '../components/Panel'
import { Pill } from '../components/Pill'
import { Progress } from '../components/Progress'
import { Tag, type TagTone } from '../components/Tag'
import { TextTabs } from '../components/TextTabs'
import { useToast } from '../components/Toast'
import { agentById, type Decision, type Outcome } from '../data'
import { cx } from '../lib/cx'
import { money, percent } from '../lib/format'
import { gsap, prefersReducedMotion } from '../lib/motion'
import { useStore } from '../lib/store'

const tone: Record<Outcome, TagTone> = {
  'Auto-executed': 'ok',
  'Awaiting approval': 'watch',
  Escalated: 'risk',
  Approved: 'ok',
}

const FILTERS = ['All', 'Awaiting', 'Autonomous'] as const
type Filter = (typeof FILTERS)[number]

/** The live decision ledger: what the agents did, what still needs a person. */
export function DecisionStream({ decisions, limit = 8 }: { decisions: Decision[]; limit?: number }) {
  const { approve, approveAll, settings } = useStore()
  const toast = useToast()
  const [filter, setFilter] = useState<Filter>('All')
  const [expanded, setExpanded] = useState(false)
  const [traceId, setTraceId] = useState<string | null>(null)
  const [flashId, setFlashId] = useState<string | null>(null)
  const outcomes = useRef<Record<string, Outcome> | null>(null)

  // An outcome changed by the operator gets one ochre wash, then settles.
  useEffect(() => {
    const previous = outcomes.current
    outcomes.current = Object.fromEntries(decisions.map((d) => [d.id, d.outcome])) as Record<string, Outcome>
    if (!previous) return
    const changed = decisions.find((d) => previous[d.id] && previous[d.id] !== d.outcome)
    if (!changed) return
    if (prefersReducedMotion()) return
    setFlashId(changed.id)
    const timer = window.setTimeout(() => setFlashId(null), 1000)
    return () => window.clearTimeout(timer)
  }, [decisions])

  // The evidence chain reveals step by step, only when the row is opened.
  useEffect(() => {
    if (!traceId || prefersReducedMotion()) return
    const panel = document.querySelector(`[data-trace="${traceId}"]`)
    if (!panel) return
    const steps = panel.querySelectorAll('[data-trace-step]')
    const tween = gsap.fromTo(steps, { opacity: 0, x: -6 }, { opacity: 1, x: 0, duration: 0.3, stagger: 0.08, ease: 'soft' })
    return () => {
      tween.kill()
    }
  }, [traceId])

  const rows = useMemo(() => {
    const list =
      filter === 'Awaiting'
        ? decisions.filter((d) => d.outcome === 'Awaiting approval')
        : filter === 'Autonomous'
          ? decisions.filter((d) => d.outcome === 'Auto-executed' || d.outcome === 'Approved')
          : decisions
    return expanded ? list : list.slice(0, limit)
  }, [decisions, filter, expanded, limit])

  const pending = decisions.filter((d) => d.outcome === 'Awaiting approval')
  const pendingValue = pending.reduce((s, d) => s + d.value, 0)

  const onApprove = (d: Decision) => {
    approve(d.id)
    toast.show({ tone: 'success', title: 'Approved', body: `${d.action} · ${d.subject}` })
  }

  return (
    <Panel
      id="ledger"
      title="Decision ledger"
      meta={`${decisions.length} logged · ${pending.length} awaiting`}
      actions={<TextTabs label="Decision filter" variant="caps" options={FILTERS} value={filter} onChange={setFilter} className="gap-4" />}
    >
      {pending.length > 0 && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-y border-line py-3">
          <p className="text-[13px] text-muted">
            <span className="tnum font-mono text-fg">{money(pendingValue)}</span> is waiting on a human
          </p>
          <Pill
            size="sm"
            variant="outline"
            icon={<Check strokeWidth={2} />}
            onClick={() => {
              approveAll()
              toast.show({ tone: 'success', title: `Approved ${pending.length} decisions`, body: 'Written to the audit log under your name.' })
            }}
          >
            Approve all
          </Pill>
        </div>
      )}

      <ul key={`${filter}-${expanded}`} className={cx('swap-in divide-y divide-line', pending.length === 0 && 'border-t border-line')}>
        {rows.map((d) => {
          const agent = agentById(d.agentId)
          const isPending = d.outcome === 'Awaiting approval'
          const open = traceId === d.id
          const gatePassed = d.confidence >= settings.confidenceFloor && d.value <= settings.approvalLimit
          return (
            <li
              key={d.id}
              data-decision={d.id}
              className={cx(
                'grid grid-cols-[42px_minmax(0,1fr)] gap-x-3 gap-y-2 py-3.5 sm:grid-cols-[46px_minmax(0,1fr)_92px_130px] sm:items-center',
                flashId === d.id && 'flash-row',
              )}
            >
              <span className="tnum pt-0.5 font-mono text-[11.5px] text-faint sm:pt-0">{d.time}</span>
              <div className="min-w-0">
                <p className="text-[14px] leading-snug">{d.action}</p>
                <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[12px] text-muted">
                  <span className="truncate">{d.subject}</span>
                  <span aria-hidden="true" className="text-faint">·</span>
                  <span className="whitespace-nowrap">{agent?.name}</span>
                </p>
              </div>

              <div className="col-start-2 flex items-center gap-2 sm:col-start-auto sm:block">
                <Progress value={d.confidence} label={`${d.action} confidence`} className="max-w-[52px] sm:max-w-none" />
                <span className="tnum mt-1.5 font-mono text-[11px] text-muted">{percent(d.confidence)}</span>
              </div>

              <div className="col-start-2 flex flex-col items-start gap-1.5 sm:col-start-auto sm:items-end">
                <div className="flex w-full items-center justify-between gap-3 sm:justify-end">
                  <span className="tnum font-mono text-[12px] text-muted">{d.value ? money(d.value) : '—'}</span>
                  {isPending ? (
                    <Pill size="sm" variant="outline" onClick={() => onApprove(d)}>
                      Approve
                    </Pill>
                  ) : (
                    <Tag tone={tone[d.outcome]} className="sm:w-[130px] sm:justify-end">
                      {d.outcome}
                    </Tag>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setTraceId(open ? null : d.id)}
                  aria-expanded={open}
                  aria-controls={`trace-${d.id}`}
                  className="caps inline-flex min-h-7 cursor-pointer items-center gap-1 text-[9px] tracking-[0.18em] text-muted transition-colors hover:text-fg"
                >
                  {open ? 'Hide trace' : 'Trace'}
                  <ChevronDown aria-hidden="true" className={cx('size-3 transition-transform duration-200', open && 'rotate-180')} strokeWidth={1.75} />
                </button>
              </div>

              {open && (
                <div id={`trace-${d.id}`} data-trace={d.id} className="col-span-2 sm:col-span-4">
                  <p className="caps border-t border-line-soft pt-3 text-[9px] tracking-[0.18em] text-muted">Evidence chain · sample</p>
                  <ol className="mt-2 grid gap-2 sm:grid-cols-5 sm:gap-3">
                    {[
                      ['Signal', d.subject],
                      ['Confidence', percent(d.confidence)],
                      ['Policy gate', gatePassed ? 'Inside policy' : 'Waits for a person'],
                      ['Agent', agent?.name ?? d.agentId],
                      ['Outcome', d.outcome],
                    ].map(([label, value], i) => (
                      <li key={label} data-trace-step className="min-w-0 border-t border-line-soft pt-2 sm:border-t-0 sm:border-l sm:pt-0 sm:pl-3">
                        <p className="caps text-[8.5px] tracking-[0.16em] text-faint">
                          {String(i + 1).padStart(2, '0')} · {label}
                        </p>
                        <p className="mt-1 text-[12px] leading-snug text-muted">{value}</p>
                      </li>
                    ))}
                  </ol>
                </div>
              )}
            </li>
          )
        })}
      </ul>

      {filter === 'All' && decisions.length > rows.length && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="caps mt-4 inline-flex min-h-10 cursor-pointer items-center gap-2 text-[10px] tracking-[0.2em] text-muted transition-colors hover:text-fg"
        >
          Show all {decisions.length} <span aria-hidden="true">→</span>
        </button>
      )}
    </Panel>
  )
}
