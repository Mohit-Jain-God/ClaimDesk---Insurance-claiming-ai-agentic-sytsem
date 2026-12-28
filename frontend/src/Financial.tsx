import { useState } from 'react'
import { ChevronRight, ShieldCheck } from 'lucide-react'
import { money, paise, type Detail, type Snapshot, type Ledger, type Send, type Totals } from './caseApi'

const issuers: Record<string, string> = { cedar: 'Cedar Health', harbour: 'Harbour Care' }
const colors = ['#514ad7', '#008677', '#ba660b', '#6c7793']
export function Metrics({ t }: { t: Totals }) {
  return (
    <div className={'metrics' + (money(t.gross).length > 11 ? ' wide' : '')}>
      {[
        ['Your estimated share', money(t.patient)],
        ['Total medical expenses', money(t.gross)],
        ['Eligible expenses', money(t.eligible)],
        ['Insurance estimate', money(t.insured)],
      ].map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <b>{v}</b>
        </div>
      ))}
    </div>
  )
}
function Benefits({ item, paid }: { item: Detail; paid: number }) {
  return (
    <div>
      <h3>{issuers[item.terms.provider]}</h3>
      <small>
        {item.terms.policy_id} · {item.terms.relationship}
      </small>
      {Object.entries({
        'Deductible before': item.deductible_before,
        Applied: item.deductible_applied,
        'Deductible left': item.deductible_after,
        Copay: item.copayment,
        ['Coinsurance · ' + item.terms.coinsurance_bps / 100 + '%']: item.coinsurance,
        'OOP relief': item.oop_relief,
        'Cover before bill': item.remaining_cover,
        'Treatment limit': item.terms.sublimit,
        Standalone: item.normal,
        Contribution: paid,
      }).map(([name, n]) => (
        <div className="row fact" key={name}>
          {name}
          <b>{money(n)}</b>
        </div>
      ))}
    </div>
  )
}
function Patient({ x, patient, single }: { x: Ledger; patient: string; single: boolean }) {
  return (
    <section className="patient stack">
      <h3>
        {patient} · {issuers[x.first.terms.provider]} →{' '}
        {single ? 'Primary only' : issuers[x.second.terms.provider]}
      </h3>
      <div className={'shares' + (money(x.bill.gross).length > 11 ? ' wide' : '')}>
        {[x.primary, x.secondary, x.patient].map((n, i) => (
          <div key={i}>
            <small>{['Primary', 'Secondary', 'Your share'][i]}</small>
            <b>{money(n)}</b>
          </div>
        ))}
      </div>
      <details>
        <summary>
          <ChevronRight size={16} />
          Inspect financial ledger
        </summary>
        <p>
          Of {money(x.bill.gross)} submitted, {money(x.eligible)} is eligible. The employee plan
          contributes {money(x.primary)}, leaving {money(x.balance)}.{' '}
          {single
            ? 'The second plan is disabled in this comparison.'
            : 'The dependent plan contributes the smaller of its ' +
              money(x.second.normal) +
              ' standalone benefit and the eligible balance.'}{' '}
          Your share including uncovered items is {money(x.patient)}.
        </p>
        <p>
          Excluded {money(x.bill.excluded)} · Non-payable {money(x.bill.nonpayable)} · Adjustments{' '}
          {money(x.bill.adjustment)} · Advance {money(x.bill.advance)} (settlement only)
        </p>
        <div className="pair">
          <Benefits item={x.first} paid={x.primary} />
          {!single && <Benefits item={x.second} paid={x.secondary} />}
        </div>
      </details>
    </section>
  )
}

type Flow = { member: string; kind: string; amount: number; payer: string; plan: string; color: number }
export function Sankey({ v, items }: { v: Snapshot; items: Ledger[] }) {
  const [filter, setFilter] = useState('')
  const [percent, setPercent] = useState(false)
  const [company, setCompany] = useState(false)
  const [highlight, setHighlight] = useState('')
  const [tip, setTip] = useState('')
  const names = items.map((x, i) => v.sources[i][0].patient + ' · ' + x.first.terms.member_id)
  const all: Flow[] = []
  items.forEach((x, i) => {
    const member = names[i]
    if (filter && filter !== member) return
    const add = (kind: string, amount: number, payer: string, plan: string, color: number) =>
      all.push({ member, kind, amount, payer, plan, color })
    for (const side of ['first', 'second'] as const) {
      const code = x[side].terms.provider
      const role = side === 'first' ? 'Primary' : 'Secondary'
      add(
        'Eligible',
        side === 'first' ? x.primary : x.secondary,
        role,
        issuers[code],
        company ? (code === 'cedar' ? 0 : 1) : side === 'first' ? 0 : 1,
      )
    }
    add('Eligible', (v.scenario?.totals || v.totals!).eligible_patient[i], 'Patient', 'Patient', 2)
    add('Excluded', x.bill.excluded, 'Patient', 'Patient', 2)
    add('Non-payable', x.bill.nonpayable, 'Patient', 'Patient', 2)
    add('Adjustment', x.bill.adjustment, 'Adjustment', 'Adjustment', 3)
  })
  const total = filter
    ? items[names.indexOf(filter)].bill.gross
    : (v.scenario?.totals || v.totals!).gross
  const display = (amount: number) =>
    percent
      ? amount > 0 && (amount * 100) / total < 0.01
        ? '<0.01%'
        : (total ? (amount * 100) / total : 0).toFixed(2) + '%'
      : money(amount)
  const flows = all.filter((f) => f.amount > 0)
  const height = 190
  const width = (f: Flow) => (total ? (height * f.amount) / total : 0)
  const nodes = [
    (f: Flow) => 'Expenses',
    (f: Flow) => f.member,
    (f: Flow) => f.kind,
    (f: Flow) => (company ? f.plan : f.payer),
  ]
  const x = [10, 220, 445, 682]
  const groups = nodes.map((fn) => [...new Set(flows.map(fn))])
  const y = nodes.map((fn, col) => {
    let offset = 40 - (groups[col].length - 1) * 6
    const coords = new Map<Flow, number>()
    for (const name of groups[col]) {
      for (const f of flows.filter((f) => fn(f) === name)) {
        coords.set(f, offset)
        offset += width(f)
      }
      offset += 12
    }
    return coords
  })
  const label = (f: Flow) =>
    [f.member, f.kind, f.payer, f.plan === f.payer ? '' : f.plan, display(f.amount)]
      .filter(Boolean)
      .join(' · ')
  const legend = company
    ? ['Cedar Health', 'Harbour Care', 'Patient', 'Adjustment']
    : ['Primary', 'Secondary', 'Patient', 'Adjustment']
  return (
    <section className="card stack sankey">
      <div className="row">
        <h2>Where the bill goes</h2>
        <div className="inline">
          {['₹', '%'].map((k, i) => (
            <button
              key={k}
              aria-label={i ? 'Percentages' : 'Currency'}
              className="chip"
              aria-pressed={percent === !!i}
              onClick={() => {
                setPercent(!!i)
                setTip('')
              }}
            >
              {k}
            </button>
          ))}
        </div>
      </div>
      <div className="pair">
        <select
          aria-label="Filter patient"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value)
            setTip('')
          }}
        >
          <option value="">All patients</option>
          {names.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
        <select
          aria-label="Group contributions by"
          value={company ? 'company' : 'priority'}
          onChange={(e) => {
            setCompany(e.target.value === 'company')
            setHighlight('')
            setTip('')
          }}
        >
          <option value="priority">Payer priority</option>
          <option value="company">Insurance company</option>
        </select>
      </div>
      <div className="row stages">
        <small>Bill</small>
        <small>Patient</small>
        <small>Eligibility</small>
        <small>Paid by</small>
      </div>
      <svg
        preserveAspectRatio="none"
        viewBox="0 0 700 270"
        role="group"
        aria-label="Proportional flow from submitted expenses to contributions"
      >
        {flows.map((f, i) => (
          <g
            key={i}
            tabIndex={0}
            role="button"
            aria-label={label(f)}
            onMouseEnter={() => setTip(label(f))}
            onFocus={() => setTip(label(f))}
            onClick={() => setTip(label(f))}
            onKeyDown={(e) => {
              if (e.key === 'Enter') setTip(label(f))
            }}
            opacity={!highlight || [f.payer, f.plan].includes(highlight) ? 1 : 0.13}
          >
            {x.slice(0, -1).map((a, k) => {
              const b = x[k + 1],
                mid = (a + b) / 2,
                top = y[k].get(f)!,
                end = y[k + 1].get(f)!,
                h = width(f)
              return (
                <path
                  key={k}
                  fill={colors[f.color]}
                  fillOpacity={0.53}
                  d={[
                    'M',
                    a,
                    top,
                    'C',
                    mid,
                    top,
                    mid,
                    end,
                    b,
                    end,
                    'v',
                    h,
                    'C',
                    mid,
                    end + h,
                    mid,
                    top + h,
                    a,
                    top + h,
                    'Z',
                  ].join(' ')}
                />
              )
            })}
            {x.map((a, k) => (
              <rect
                key={a}
                x={a - 4}
                width="9"
                y={y[k].get(f)!}
                height={width(f)}
                fill={colors[f.color]}
              />
            ))}
          </g>
        ))}
      </svg>
      <div className="inline">
        {groups[1].map((n) => (
          <small key={n}>
            {n} · {display(items[names.indexOf(n)].bill.gross)}
          </small>
        ))}
      </div>
      <small className="tooltip" aria-live="polite">
        {tip || 'Select a flow for details · ' + money(total) + ' submitted'}
      </small>
      <div className="inline">
        {legend.map((name, i) => (
          <button
            className="chip"
            key={name}
            aria-pressed={highlight === name}
            onClick={() => setHighlight(highlight === name ? '' : name)}
          >
            <i style={{ background: colors[i] }} />
            {name} {display(all.filter((f) => f.color === i).reduce((sum, f) => sum + f.amount, 0))}
          </button>
        ))}
      </div>
      <details>
        <summary>
          <ChevronRight size={16} />
          View flow table
        </summary>
        <table>
          <thead>
            <tr>
              <th>Patient</th>
              <th>Expense</th>
              <th>Responsibility</th>
              <th>Share</th>
            </tr>
          </thead>
          <tbody>
            {all.map((f, i) => (
              <tr key={i}>
                <td>{f.member}</td>
                <td>{f.kind}</td>
                <td>
                  {f.payer} {f.plan !== f.payer && f.plan}
                </td>
                <td>{display(f.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  )
}
export function Financial({
  v,
  select,
  detailed,
}: {
  v: Snapshot
  select: (k: string) => void
  detailed: boolean
}) {
  const items = v.scenario?.ledgers || v.output!.ledgers
  const t = v.scenario?.totals || v.totals!
  const [follow, setFollow] = useState('')
  const [err, setErr] = useState('')
  return (
    <>
      <section className="card stack">
        <div className="row">
          <h2>Combined bills · {money(t.gross)}</h2>
          <span className="verified">
            <ShieldCheck size={17} />
            Reconciled
          </span>
        </div>
        <Metrics t={t} />
        <small>
          {t.coverage}% of expenses covered · {items.length}{' '}
          {items.length === 1 ? 'patient' : 'patients'} ·{' '}
          {
            new Set(
              items.flatMap((x) => [
                x.first.terms.policy_id,
                ...(v.scenario?.change.primary_only &&
                v.scenario.change.member === x.first.terms.member_id
                  ? []
                  : [x.second.terms.policy_id]),
              ]),
            ).size
          }{' '}
          policies ·{' '}
          {v.records?.some((r) => r.fields.some((f) => ['net', 'gross'].includes(f.field)))
            ? 'Invoice'
            : 'Estimated bill'}
        </small>
        <p>
          These are simulated contributions under campus-v1. Actual payments require confirmed terms and
          insurer review.
        </p>
        <div className="inline">
          <button className="primary" onClick={() => select('chat')}>
            Ask a follow-up
          </button>
          <button className="outline" onClick={() => select('compare')}>
            Compare scenarios
          </button>
          <button className="outline" onClick={() => select('outputs')}>
            Reports &amp; audio
          </button>
        </div>
      </section>
      {detailed && <Sankey v={v} items={items} />}
      <section className="card stack">
        <div className="row">
          <h2>By patient</h2>
          <button className="link" onClick={() => select('policy')}>
            Review benefit terms
          </button>
        </div>
        {items.map((x, i) => (
          <Patient
            key={i}
            x={x}
            patient={v.sources[i][0].patient}
            single={
              !!v.scenario?.change.primary_only && v.scenario.change.member === x.first.terms.member_id
            }
          />
        ))}
        <div className="inline">
          {!detailed && (
            <button className="outline" onClick={() => select('financial')}>
              View calculation &amp; flow
            </button>
          )}
          <button
            className="link"
            onClick={() => {
              setErr('')
              if (v.scenario) {
                setFollow(v.scenario.explanation)
                return
              }
              fetch('/api/cases/' + v.case_id + '/explain', { method: 'POST' })
                .then((r) => r.json())
                .then((x) => setFollow(x.join(' ')))
                .catch(() => setErr('Unable to retrieve estimate. Refresh the case.'))
            }}
          >
            Explain my share
          </button>
        </div>
        {follow && <p>{follow}</p>}
        {err && <p role="alert">{err}</p>}
      </section>
    </>
  )
}
export function Compare({
  v,
  send,
  busy,
  single = false,
}: {
  v: Snapshot
  send: Send
  busy: boolean
  single?: boolean
}) {
  const [error, setError] = useState('')
  return (
    <section className="card stack">
      <h2>Compare scenarios</h2>
      <p>
        Change assumptions for one patient. Each comparison starts from the original schedules. The
        employee plan stays first.
      </p>
      {v.scenario && (
        <div className="stack">
          <h3>Hypothetical · change in your share {money(v.scenario.difference)}</h3>
          <table>
            <thead>
              <tr>
                <th>Estimate</th>
                <th>Original</th>
                <th>What if</th>
              </tr>
            </thead>
            <tbody>
              {(['gross', 'primary', 'secondary', 'insured', 'patient'] as const).map((k) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{money(v.totals![k])}</td>
                  <td>{money(v.scenario!.totals[k])}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>{v.scenario.explanation}</p>
        </div>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          setError('')
          const data = new FormData(e.currentTarget)
          try {
            const change: Record<string, unknown> = {
              member: data.get('member'),
              payer: data.get('payer'),
              primary_only: data.has('primary_only'),
            }
            for (const k of ['gross', 'remaining', 'deductible', 'sublimit', 'coinsurance_bps'])
              if (data.get(k)) change[k] = paise(String(data.get(k)))
            send('Compare these hypothetical changes', { change })
          } catch (e) {
            setError((e as Error).message)
          }
        }}
      >
        <fieldset disabled={busy} className="stack">
          <div className="pair">
            <label>
              Patient
              <select name="member">
                {v.sources.map(([p]) => (
                  <option key={p.terms.member_id} value={p.terms.member_id}>
                    {p.patient}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Plan to change
              <select name="payer">
                <option value="first">Primary</option>
                <option value="second">Secondary</option>
              </select>
            </label>
            {[
              'Bill total (₹)',
              'Remaining cover (₹)',
              'Remaining deductible (₹)',
              'Treatment limit (₹)',
              'Coinsurance (%)',
            ].map((label, i) => (
              <label key={label}>
                {label}
                <input
                  inputMode="decimal"
                  name={['gross', 'remaining', 'deductible', 'sublimit', 'coinsurance_bps'][i]}
                  placeholder="Unchanged"
                />
              </label>
            ))}
          </div>
          <label className="check">
            <input type="checkbox" name="primary_only" defaultChecked={single} />
            Use only primary insurance
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary">Calculate comparison</button>
        </fieldset>
      </form>
    </section>
  )
}
