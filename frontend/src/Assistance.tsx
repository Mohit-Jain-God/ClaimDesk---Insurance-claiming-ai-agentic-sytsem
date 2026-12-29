import { useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Clipboard, Check, ShieldCheck } from 'lucide-react'
import type { Go, Route } from './Support'
import './assistance.css'

type Help = {
  suggested: Route
  action: { title: string; action: string; ask: string }
  state: {
    admission: string
    cashless: string
    payment: string
    conflict: boolean
    hypothetical: boolean
  }
  papers: { title: string; status: string; pages: number[] }[]
  notice: string
  evidence: { page: number; quote: string }[]
  money: { entity: string; paise: number | null; span: string }[]
}
type Edition = { product: string; version: string; id: string; profile: string }
export const inr = (n: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(n / 100)
export async function post<T>(endpoint: string, data: unknown): Promise<T> {
  const r = await fetch('/api/records/' + endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  const j = await r.json()
  if (!r.ok) throw Error(typeof j.detail === 'string' ? j.detail : 'Check the details and try again.')
  return j
}
export function useEditions() {
  const [list, setList] = useState<Edition[]>([])
  useEffect(() => {
    fetch('/api/intelligence/policies')
      .then((r) => (r.ok ? r.json() : []))
      .then(setList)
      .catch(() => setList([]))
  }, [])
  return list
}
export function Message({ text }: { text: string }) {
  const [status, set] = useState('')
  return (
    <div className="as-message stack">
      <strong>Message to copy</strong>
      <p>{text}</p>
      <button
        className="outline"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(text)
            set('Copied')
          } catch {
            set('Select the message above to copy it.')
          }
        }}
      >
        {status === 'Copied' ? <Check size={16} /> : <Clipboard size={16} />}
        {status || 'Copy message'}
      </button>
    </div>
  )
}
const starts: Record<string, string> = {
  hospital: 'I am in hospital now. Can I use cashless care?',
  paid: 'I paid the full hospital bill. Which records do I need for reimbursement?',
}
const names: Partial<Record<Route, string>> = {
  hospital: 'Hospital guidance',
  paid: 'Prepare reimbursement',
  check: 'Check treatment',
  library: 'Ask about a policy',
  rejection: 'Review the decision',
  bill: 'Check the bill',
  settlement: 'Reconcile a settlement',
}
export function Assistance({
  go,
  mode,
  initial = '',
}: {
  go: Go
  mode: 'hospital' | 'paid' | 'home'
  initial?: string
}) {
  const [text, set] = useState(initial || starts[mode] || '')
  const [answer, show] = useState<Help>()
  const [busy, wait] = useState(false)
  const [error, warn] = useState('')
  const [edition, select] = useState('')
  const [papers, mark] = useState<Record<string, string>>({})
  const list = useEditions()
  const home = mode === 'home'
  const hospital = mode === 'hospital'
  function change(t: string) {
    set(t)
    show(undefined)
    warn('')
  }
  async function ask(e: FormEvent) {
    e.preventDefault()
    wait(true)
    show(undefined)
    warn('')
    try {
      show(await post<Help>('assistance', { question: text, edition, papers }))
    } catch (e) {
      warn((e as Error).message)
    } finally {
      wait(false)
    }
  }
  const f = (
    <form className="stack" onSubmit={ask}>
      <fieldset className="stack" disabled={busy}>
        <label>
          {home ? 'Not sure where to start?' : 'What has happened so far?'}
          <textarea
            rows={home ? 2 : 3}
            value={text}
            required
            maxLength={1200}
            placeholder="Tell us what happened. Leave out names and IDs."
            onChange={(e) => change(e.target.value)}
          />
        </label>
        {hospital && (
          <div className="as-flex">
            {[
              ['Pending', 'The hospital submitted my cashless request. Approval is still pending.'],
              ['Declined', 'My hospital refused to accept cashless.'],
              ['Deposit paid', 'I am admitted and paid a deposit.'],
            ].map(([label, t]) => (
              <button type="button" className="outline" key={label} onClick={() => change(t)}>
                {label}
              </button>
            ))}
          </div>
        )}
        {!home && (
          <label>
            Policy wording (optional)
            <select
              value={edition}
              onChange={(e) => {
                select(e.target.value)
                change(text)
              }}
            >
              <option value="">General guidance</option>
              {list.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.product} · {v.version}
                </option>
              ))}
            </select>
          </label>
        )}
        <button className="primary" disabled={!text.trim()}>
          {busy ? 'Checking…' : home ? 'Suggest a next step' : 'Check my next step'}
          <ArrowRight size={16} />
        </button>
      </fieldset>
      {error && (
        <div role="alert" className="alert">
          {error}
        </div>
      )}
    </form>
  )
  const result = answer && (
    <div className="stack" aria-live="polite">
      <h2>{answer.action.title}</h2>
      <p>{answer.action.action}</p>
      {answer.state.conflict && (
        <p className="alert">The statements conflict. Check the most recent written status.</p>
      )}
      {answer.state.hypothetical && <small>A hypothetical event is unconfirmed.</small>}
      {answer.suggested !== mode && (
        <button className="outline" onClick={() => go(answer.suggested)}>
          {names[answer.suggested]}
          <ArrowRight size={16} />
        </button>
      )}
      {home ? (
        <small>Prefer a different option? Choose any situation below.</small>
      ) : (
        <>
          <Message key={answer.action.ask} text={answer.action.ask} />
          {answer.money.map((v, i) => (
            <div key={i}>
              {v.entity} · {v.span} → {v.paise === null ? 'Needs review' : inr(v.paise)}
            </div>
          ))}
          {edition && (
            <div className="stack">
              <h3>What the wording says</h3>
              <p>{answer.notice}</p>
              {answer.evidence.map((v, i) => (
                <details key={i}>
                  <summary>Read passage · p. {v.page}</summary>
                  <p>{v.quote}</p>
                  <a
                    href={'/api/intelligence/policies/' + edition + '/source#page=' + v.page}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open original
                  </a>
                </details>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
  if (home)
    return (
      <details className="as-start">
        <summary>Describe your situation for a suggested next step</summary>
        <div className="as-grid">
          {f}
          {result || (
            <p>
              Tell us about the visit, any payment and the latest insurer message. We’ll suggest a tool.
              You decide what to open.
            </p>
          )}
        </div>
      </details>
    )
  return (
    <section className="stack as-page">
      <button className="gc-link" onClick={() => go('home')}>
        <ArrowLeft size={16} />
        All tasks
      </button>
      <h1>{hospital ? 'At the hospital now' : 'Prepare for reimbursement'}</h1>
      <p>
        {hospital
          ? 'Urgent care comes first. Ask someone to help with insurance while you receive care.'
          : 'Use this checklist to prepare your records. Your insurer confirms what is required and when it is due.'}
      </p>
      <div className="as-grid">
        <div className="card stack">
          {f}
          {result}
        </div>
        <aside className="card stack">
          {hospital ? (
            <>
              <h2>Start at the hospital insurance desk</h2>
              <ol>
                <li>
                  Have your health card or policy reference and ID ready. Ask whether the hospital
                  accepts your plan.
                </li>
                <li>
                  Ask who will send the admission note and cost estimate to the insurer or claims
                  administrator.
                </li>
                <li>
                  If a request exists, get its reference and ask what’s missing. An initial approval may
                  change after the final bill.
                </li>
                <li>
                  If refused, request written reasons and keep the final bill, receipts and discharge
                  summary. Ask whether reimbursement is possible.
                </li>
              </ol>
              {!answer && (
                <Message text="Please check my eligibility and whether a cashless request has been sent. Could I have the reference number and a list of any pending documents?" />
              )}
            </>
          ) : (
            <>
              <h2>My document checklist</h2>
              <small>
                Mark what you have. Items without a page reference are suggestions to confirm. No files
                are sent.
              </small>
              {(
                answer?.papers ||
                [
                  'Final invoice',
                  'Payment receipts',
                  'Discharge summary',
                  'Claim form',
                  'Clinical report',
                  'Prescriptions',
                  'Diagnostic reports',
                  'Settlement statement',
                ].map((title) => ({ title, pages: [] }))
              ).map((v) => (
                <label key={v.title}>
                  {v.title}
                  {v.pages.length ? ' · p. ' + v.pages.join(', ') : ''}
                  <select
                    value={papers[v.title] || 'Check requirement'}
                    onChange={(e) => mark({ ...papers, [v.title]: e.target.value })}
                  >
                    <option>Check requirement</option>
                    <option>Available</option>
                    <option>Needs correction</option>
                  </select>
                </label>
              ))}
              <p role="status">
                {Object.values(papers).filter((v) => v === 'Available').length} available ·{' '}
                {Object.values(papers).filter((v) => v === 'Needs correction').length} need correction
              </p>
              <button className="outline" onClick={() => go('settlement')}>
                I have a settlement statement
              </button>
            </>
          )}
          <small>
            <ShieldCheck size={16} /> ClaimDesk cannot verify your enrollment, submit or track a request,
            or confirm payment.
          </small>
        </aside>
      </div>
    </section>
  )
}
const inputs = {
  gross: 'Net hospital bill',
  eligible: 'Eligible amount',
  received: 'Total insurer payments received',
  deposit: 'Patient payments and deposits',
  requested: 'Balance requested by hospital (optional)',
}
export function Settlement({ go, example = false }: { go: Go; example?: boolean }) {
  const [v, set] = useState<Record<string, string>>(
    example
      ? {
          gross: '2 lakh',
          eligible: '1,95,000',
          received: '1.7 lakh',
          deposit: '20k',
          requested: '15,000',
        }
      : {},
  )
  const [data, show] = useState<Record<string, number>>()
  const [busy, wait] = useState(false)
  const [ok, confirm] = useState(false)
  const [error, warn] = useState('')
  return (
    <section className="stack as-page">
      <button className="gc-link" onClick={() => go('home')}>
        <ArrowLeft size={16} />
        All tasks
      </button>
      <h1>What’s still due at the hospital?</h1>
      <p>
        {example ? 'Fictional example. Edit any figure. ' : ''}Use your final bill after discounts and
        confirmed credits. Exclude approvals that haven’t been paid.
      </p>
      <div className="as-grid">
        <form
          className="card stack"
          onSubmit={async (e) => {
            e.preventDefault()
            show(undefined)
            warn('')
            wait(true)
            try {
              show(await post<Record<string, number>>('settlement', { ...v, confirmed: ok }))
            } catch (e) {
              warn((e as Error).message)
            } finally {
              wait(false)
            }
          }}
        >
          <fieldset className="stack" disabled={busy}>
            {Object.entries(inputs).map(([k, label]) => (
              <label key={k}>
                {label} (₹)
                <input
                  maxLength={40}
                  required={k !== 'requested'}
                  value={v[k] || ''}
                  onChange={(e) => {
                    set({ ...v, [k]: e.target.value })
                    show(undefined)
                    confirm(false)
                    warn('')
                  }}
                />
              </label>
            ))}
            <label className="as-check">
              <input
                type="checkbox"
                checked={ok}
                onChange={(e) => {
                  confirm(e.target.checked)
                  show(undefined)
                }}
              />
              I checked the credits against the statement and counted each payment once.
            </label>
            <button className="primary" disabled={!ok}>
              Reconcile payments
            </button>
          </fieldset>
          {error && <p role="alert">{error}</p>}
        </form>
        <div className="card stack" aria-live="polite">
          {data ? (
            <>
              <h2>{data.possible_refund ? 'Possible refund to check' : 'Remaining hospital balance'}</h2>
              <strong className="as-price">{inr(data.possible_refund || data.remaining)}</strong>
              <div className="as-bar" aria-hidden="true">
                <span style={{ width: (data.received / data.gross) * 100 + '%' }} />
              </div>
              {Object.entries({
                gross: 'Net bill',
                received: 'Insurer credits',
                liability: 'Your share before deposits',
                deposit: 'Patient payments',
                outside: 'Outside eligible expenses',
                unexplained: 'Eligible but unpaid by insurance',
              }).map(([k, name]) => (
                <div className="row" key={k}>
                  <span>{name}</span>
                  <strong>{inr(data[k])}</strong>
                </div>
              ))}
              {data.unexplained > 0 && (
                <p>
                  Ask the insurer why {inr(data.unexplained)} was unpaid. The statement figures alone
                  cannot explain the deduction.
                </p>
              )}
              {data.difference !== null && (
                <b>
                  {data.difference === 0
                    ? 'The requested amount matches.'
                    : inr(Math.abs(data.difference)) +
                      (data.difference > 0 ? ' more' : ' less') +
                      ' requested than the calculated balance.'}
                </b>
              )}
              <Message
                text={
                  'Please confirm the net bill of ' +
                  inr(data.gross) +
                  ', insurer credits of ' +
                  inr(data.received) +
                  ' and my payments of ' +
                  inr(data.deposit) +
                  '. Please explain any difference or refund.'
                }
              />
            </>
          ) : (
            <>
              <h2>What counts as a payment?</h2>
              <p>
                Use credits the hospital has actually received. If you have paid nothing, enter 0. Leave
                the requested balance blank if unknown.
              </p>
              <button className="outline" onClick={() => go('bill')}>
                Check a hospital bill instead
              </button>
            </>
          )}
        </div>
      </div>
    </section>
  )
}

type Comparison = { a_first: number; b_first: number; lower: 'a_first' | 'b_first' | 'equal' }

export function CompareOrders() {
  const [result, show] = useState<Comparison>()
  const [error, warn] = useState('')
  const [busy, wait] = useState(false)
  const [confirmed, confirm] = useState(false)
  function reset() {
    show(undefined)
    warn('')
    confirm(false)
  }
  async function compare(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    reset()
    wait(true)
    try {
      show(
        await post<Comparison>('compare-orders', {
          gross: form.get('gross'),
          source_a: form.get('source_a'),
          source_b: form.get('source_b'),
          a_first: [form.get('aa'), form.get('ab')],
          b_first: [form.get('bb'), form.get('ba')],
          both_permitted: confirmed,
        }),
      )
      confirm(true)
    } catch (e) {
      warn((e as Error).message)
    } finally {
      wait(false)
    }
  }
  return (
    <details className="as-start as-page">
      <summary>Can I compare which plan pays first?</summary>
      <form className="stack" onSubmit={compare}>
        <p>
          Only compare two written estimates for the same expense when both plans allow either order. Use
          the second plan’s estimated payment after coordination. Leave this comparison unused if you
          only have policy limits.
        </p>
        <fieldset className="stack" disabled={busy}>
          <label>
            Total bill for both estimates (₹)
            <input name="gross" maxLength={40} onChange={reset} required />
          </label>
          <div className="as-grid">
            {['a', 'b'].map((id) => {
              const first = id.toUpperCase()
              const next = first === 'A' ? 'B' : 'A'
              return (
                <div key={id} className="stack">
                  <h3>Plan {first} first</h3>
                  <label>
                    Estimate reference
                    <input
                      name={'source_' + id}
                      maxLength={100}
                      onChange={reset}
                      placeholder="Document and page, no personal details"
                      required
                    />
                  </label>
                  <label>
                    Plan {first} pays first (₹)
                    <input name={id + id} maxLength={40} onChange={reset} required />
                  </label>
                  <label>
                    Plan {next} pays second (₹)
                    <input name={id + next.toLowerCase()} maxLength={40} onChange={reset} required />
                  </label>
                </div>
              )
            })}
          </div>
          <label className="as-check">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => {
                confirm(e.target.checked)
                show(undefined)
              }}
            />
            I checked both plans allow either order and these amounts are for the same bill.
          </label>
          <button className="primary" disabled={!confirmed}>
            Compare my estimates
          </button>
        </fieldset>
        {error && <p role="alert">{error}</p>}
        {result && (
          <div role="status" className="stack">
            <strong>
              {result.lower === 'equal'
                ? 'Both estimates leave the same share'
                : 'Your lower estimated share is with plan ' +
                  (result.lower === 'a_first' ? 'A' : 'B') +
                  ' first'}
            </strong>
            <p>
              Plan A first · {inr(result.a_first)} remaining
              <br />
              Plan B first · {inr(result.b_first)} remaining
            </p>
            <small>
              Based only on the two estimates you entered. ClaimDesk cannot verify the terms or guarantee
              payment.
            </small>
          </div>
        )}
      </form>
    </details>
  )
}
