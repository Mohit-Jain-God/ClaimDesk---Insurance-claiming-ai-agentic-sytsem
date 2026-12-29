import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ShieldCheck,
  Sparkles,
  BookOpen,
  ArrowUpRight,
  Calculator,
  Files,
  Plus,
  Printer,
  RefreshCw,
  CheckCircle2,
  LockKeyhole,
} from 'lucide-react'
import type { Analysis } from './api'
import './records.css'
import { Guided } from './Guided'
import { Assistance, Settlement, CompareOrders } from './Assistance'
import { ProductDemo } from './ProductDemo'
import { Group } from './Group'
import { Start, DocumentHelp, routes, type Route } from './Support'
import { PolicyQuote } from './PolicyQuote'

const root = '/api/intelligence/'
type Trace = { mode: string; model?: string; latency_ms: number }
type Edition = { id: string; insurer: string; product: string; version: string; source_url?: string }
type Answer = {
  mode?: string
  reviewWarning?: string
  conclusion?: string
  points?: { index: number; quote: string; explanation: string }[]
  trace?: Trace
  required_information?: string[]
  evidence?: { page: number; quote: string; document: string; clause?: string }[]
  intent?: {
    intents: string[]
    treatments: string[]
    people: string[]
    amounts: string[]
    clarification: string[]
  }
}
type Fact = {
  field: string
  value: string
  paise: number | null
  page: number
  quote: string
  method: string
}
type Review = {
  records: { fields: Fact[]; filename: string; issues: string[]; pages: string[] }[]
  traces: Trace[]
}
type Entry = {
  id: string
  label: string
  files: File[]
  eligible: string
  primary: string
  secondary: string
  confirmed: boolean
  live: boolean
  review?: Review
}
type Estimate = { totals: Analysis['ledger']; estimates: Analysis[] }
const fresh = (): Entry => ({
  id: crypto.randomUUID(),
  label: '',
  files: [],
  eligible: '',
  primary: '',
  secondary: '',
  confirmed: false,
  live: false,
})
const money = (p: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
  }).format(p / 100)
const fields = ['eligible', 'primary', 'secondary'] as const
const labels = ['Eligible amount', 'Primary paid', 'Secondary standalone benefit']
async function request<T>(url: string, body?: FormData | object): Promise<T> {
  const r = await fetch(
    url,
    body
      ? {
          method: 'POST',
          body: body instanceof FormData ? body : JSON.stringify(body),
          headers: body instanceof FormData ? {} : { 'Content-Type': 'application/json' },
        }
      : { cache: 'no-store' },
  )
  const data = await r.json().catch(() => null)
  if (url === root + 'policy-answer' && r.status === 503 && data?.local?.mode === 'local') {
    return { ...data.local, reviewWarning: data.detail }
  }
  if (!r.ok || !data)
    throw Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'Unable to complete this request. Check the server.',
    )
  return data
}
function Consent({
  value,
  onChange,
  what,
}: {
  value: boolean
  onChange: (v: boolean) => void
  what: string
}) {
  return (
    <label className="rc-consent">
      <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />
      <span>
        <b>Use Gemini for this review</b> Send {what} to Gemini for this request. I have permission to
        share it. Charges may apply.
      </span>
    </label>
  )
}
function Processing({ trace }: { trace?: Trace }) {
  return (
    <small className="rc-trace">
      {trace?.mode === 'live' ? 'Gemini · ' + trace.model : 'Local processing'}
      {trace ? ' · ' + trace.latency_ms + ' ms' : ''}
    </small>
  )
}
function Split({ x }: { x: Analysis['ledger'] }) {
  return (
    <div className="rc-split">
      <div className="rc-strip" aria-hidden="true">
        {[x.primary_paid_paise, x.secondary_paid_paise, x.patient_paise].map((n, i) => (
          <span key={i} style={{ flexGrow: n }} />
        ))}
      </div>
      {['Primary payment', 'Secondary contribution', 'Your share'].map((label, i) => (
        <div key={label}>
          <span>{label}</span>
          <b>{money([x.primary_paid_paise, x.secondary_paid_paise, x.patient_paise][i])}</b>
        </div>
      ))}
    </div>
  )
}

function EstimateForm({ live }: { live: boolean }) {
  const [rows, setRows] = useState([fresh()])
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [result, setResult] = useState<Estimate>()
  function invalidate() {
    setResult(undefined)
    setError('')
  }
  function update(index: number, patch: Partial<Entry>) {
    invalidate()
    setRows((old) => old.map((r, i) => (i === index ? { ...r, confirmed: false, ...patch } : r)))
  }
  async function inspect(i: number) {
    const row = rows[i]
    update(i, { review: undefined, live: false, eligible: '', primary: '', secondary: '' })
    setBusy(row.id)
    try {
      const data = new FormData()
      row.files.forEach((f) => data.append('files', f))
      data.set('mode', row.live ? 'live' : 'local')
      data.set('consent', String(row.live))
      const review = await request<Review>(root + 'documents', data)
      const amounts: Partial<Entry> = {}
      for (const key of fields) {
        const matches = review.records.flatMap((r) => r.fields.filter((f) => f.field === key))
        if (matches.length === 1 && matches[0].paise !== null)
          amounts[key] = (matches[0].paise / 100).toFixed(2)
      }
      update(i, { review, ...amounts })
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy('')
    }
  }
  async function submit(e: FormEvent) {
    e.preventDefault()
    invalidate()
    setBusy('calculate')
    try {
      const body = new FormData()
      body.set(
        'entries',
        JSON.stringify(
          rows.map(({ eligible, primary, secondary, confirmed }) => ({
            eligible,
            primary,
            secondary,
            confirmed,
          })),
        ),
      )
      rows.forEach((r, i) => r.files.forEach((f) => body.append('files' + i, f)))
      setResult(await request<Estimate>('/api/records/estimate', body))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy('')
    }
  }
  return (
    <>
      <div className="rc-heading">
        <div>
          <h1>Estimate your share</h1>
          <p>Use the amounts on your benefit statements. All figures are in INR.</p>
        </div>
        <button
          type="button"
          className="rc-link"
          disabled={!!busy}
          onClick={() => {
            invalidate()
            setRows([fresh()])
          }}
        >
          <RefreshCw size={16} />
          Clear session
        </button>
      </div>
      <div className="rc-grid">
        <form className="rc-inputs" onSubmit={submit} autoComplete="off">
          <fieldset disabled={!!busy} className="stack">
            {rows.map((r, i) => (
              <section key={r.id} className="card stack">
                <div className="row">
                  <h2>Expense {i + 1}</h2>
                  {rows.length > 1 && (
                    <button
                      className="rc-link"
                      type="button"
                      onClick={() => {
                        invalidate()
                        setRows(rows.filter((x) => x.id !== r.id))
                      }}
                    >
                      Remove
                    </button>
                  )}
                </div>
                <label>
                  Reference (optional)
                  <input
                    value={r.label}
                    placeholder="A short label for your records"
                    maxLength={64}
                    onChange={(e) => update(i, { label: e.target.value })}
                  />
                </label>
                <div className="rc-files stack">
                  <label>
                    <span>
                      <Files size={16} /> Attach statements or supporting files
                    </span>
                    <input
                      key={r.files.length ? 'selected' : 'empty'}
                      type="file"
                      multiple
                      accept=".pdf,.png,.jpg,.jpeg"
                      onChange={(e) => {
                        const files = Array.from(e.target.files || [])
                        update(i, {
                          files,
                          live: false,
                          review: undefined,
                          eligible: '',
                          primary: '',
                          secondary: '',
                        })
                      }}
                    />
                  </label>
                  <small>Optional · PDF, JPEG or PNG · 3 files and 6 pages total · 5 MB per file</small>
                  {!!r.files.length && (
                    <>
                      <p>{r.files.map((f) => f.name).join(' · ')}</p>
                      {live && r.files.length === 1 && (
                        <Consent
                          value={r.live}
                          onChange={(v) => update(i, { live: v, review: undefined })}
                          what="this complete file"
                        />
                      )}
                      {r.files.length > 1 && (
                        <small>
                          Multi-file review runs locally. Select a single file to use Gemini vision.
                        </small>
                      )}
                      <div className="row">
                        <button className="rc-link" type="button" onClick={() => inspect(i)}>
                          {busy === r.id
                            ? 'Reading…'
                            : r.live
                              ? 'Review with Gemini'
                              : 'Read files locally'}
                        </button>
                        <button
                          type="button"
                          className="rc-link"
                          onClick={() =>
                            update(i, {
                              files: [],
                              eligible: '',
                              primary: '',
                              secondary: '',
                              live: false,
                              review: undefined,
                            })
                          }
                        >
                          Remove files
                        </button>
                      </div>
                    </>
                  )}
                  {r.review && (
                    <>
                      <Processing trace={r.review.traces.at(-1)} />
                      {r.review.records.map((doc, j) => (
                        <div key={j} className="stack">
                          <b>{doc.filename}</b>
                          {doc.issues.map((msg, k) => (
                            <small key={k}>{msg}</small>
                          ))}
                          {doc.fields.map((f, k) => (
                            <details key={k}>
                              <summary>
                                {f.field.replaceAll('_', ' ')} · {f.value}
                              </summary>
                              <p>
                                Page {f.page} · {f.method}
                              </p>
                              <blockquote>{f.quote}</blockquote>
                            </details>
                          ))}
                          <details>
                            <summary>Source pages</summary>
                            {doc.pages.map((p, k) => (
                              <pre key={k}>{p}</pre>
                            ))}
                          </details>
                        </div>
                      ))}
                    </>
                  )}
                </div>
                <div className="rc-money">
                  {fields.map((k, j) => (
                    <label key={k}>
                      {labels[j]}
                      <input
                        inputMode="decimal"
                        required
                        maxLength={32}
                        value={r[k]}
                        onChange={(e) => update(i, { [k]: e.target.value })}
                      />
                    </label>
                  ))}
                </div>
                <small>
                  Use the secondary plan’s benefit on the full eligible expense. A billed total alone
                  cannot establish these amounts.
                </small>
                <label className="rc-consent">
                  <input
                    type="checkbox"
                    required
                    checked={r.confirmed}
                    onChange={(e) => update(i, { confirmed: e.target.checked, live: false })}
                  />
                  I checked the three amounts and payer order against this expense’s records.
                </label>
              </section>
            ))}
            {rows.length < 6 && (
              <button
                type="button"
                className="rc-link"
                onClick={() => {
                  invalidate()
                  setRows([...rows, fresh()])
                }}
              >
                <Plus size={16} />
                Add another expense
              </button>
            )}
            {error && (
              <p role="alert" className="alert">
                {error}
              </p>
            )}
            {rows.some((r) => r.files.length && !r.review) && (
              <small>Read the attached files before calculating.</small>
            )}
            <button className="primary" disabled={rows.some((r) => r.files.length > 0 && !r.review)}>
              <Calculator size={17} />
              {busy === 'calculate' ? 'Checking amounts…' : 'Calculate estimate'}
            </button>
          </fieldset>
        </form>
        <aside className="rc-result stack" aria-live="polite">
          <section className="card stack">
            {result ? (
              <>
                <span className="rc-eyebrow">Estimated patient share</span>
                <strong className="rc-amount">{money(result.totals.patient_paise)}</strong>
                <p>Across {money(result.totals.eligible_paise)} in eligible expenses</p>
                <Split x={result.totals} />
                {result.estimates.map((e, i) => (
                  <article key={i}>
                    <h3>{rows[i].label || 'Expense ' + (i + 1)}</h3>
                    <p>
                      After the first payment, {money(e.balance_paise)} remains. The secondary plan
                      contributes the smaller of that balance and{' '}
                      {money(e.ledger.secondary_normal_paise)}.
                    </p>
                    {rows.length > 1 && <Split x={e.ledger} />}
                  </article>
                ))}
                <small>
                  Based on confirmed amounts. Additional charges outside the eligible amount are
                  excluded. No claim has been submitted.
                </small>
                <button type="button" className="rc-link" onClick={() => window.print()}>
                  <Printer size={17} />
                  Print or save PDF
                </button>
              </>
            ) : (
              <>
                <span className="rc-eyebrow">How the estimate works</span>
                <h2>Two plans, one calculation</h2>
                <p>
                  Enter each plan’s amounts in payment order. The second payment is capped at the unpaid
                  eligible balance.
                </p>
                <p>
                  ClaimDesk has no access to your insurer account. Confirm remaining benefits with the
                  insurer before relying on an estimate.
                </p>
              </>
            )}
          </section>
          <section className="rc-note">
            <LockKeyhole size={18} />
            <p>
              Statement files are processed for this request only. Gemini receives a file only when you
              authorize and run its review. Redact personal identifiers before sharing.
            </p>
          </section>
        </aside>
      </div>
    </>
  )
}

const policyExamples = [
  'Can the hospital get paid directly?',
  'Which documents do I need for reimbursement?',
  'What is the waiting period for pre-existing conditions?',
]

function PolicyAnswer({
  answer,
  product,
  question,
}: {
  answer: Answer
  product: string
  question: string
}) {
  const evidence = answer.evidence ?? []
  const live = answer.mode === 'live'
  return (
    <>
      <div className="rc-source-line">
        <BookOpen size={17} />
        {product}
      </div>
      <div className="rc-summary">
        <h2>{evidence.length ? 'What the wording says' : 'No clear match'}</h2>
        <p>{answer.conclusion}</p>
      </div>
      {live && (
        <section className="rc-interpret">
          <h3>Gemini explanation</h3>
          {answer.points?.length ? (
            answer.points.map((point, i) => (
              <div key={i}>
                <p>{point.explanation}</p>
                <details>
                  <summary>Supporting quote · p. {evidence[point.index].page}</summary>
                  <blockquote>{point.quote}</blockquote>
                </details>
              </div>
            ))
          ) : (
            <p>Gemini found no further explanation it could support.</p>
          )}
          <small>Check the interpretation against the quoted wording.</small>
        </section>
      )}
      <div className="rc-check">
        <h3>{evidence.length ? 'What to check next' : 'Try a more specific question'}</h3>
        {answer.required_information?.map((item, i) => (
          <p key={i}>{item}</p>
        ))}
      </div>
      {evidence.length > 0 && (
        <div className="rc-evidence">
          <h3>Policy evidence</h3>
          {evidence.map((e, i) => (
            <article key={i}>
              <a
                href={root + 'policies/' + e.document + '/source#page=' + e.page}
                target="_blank"
                rel="noreferrer"
              >
                Open page {e.page}
                {e.clause?.includes('.') ? ' · Clause ' + e.clause : ''} <ArrowUpRight size={14} />
              </a>
              <details>
                <summary>Read passage</summary>
                <PolicyQuote quote={e.quote} query={question} />
              </details>
            </article>
          ))}
        </div>
      )}
      {answer.reviewWarning ? (
        <small role="status">{answer.reviewWarning}</small>
      ) : (
        <small className="rc-trace">
          {live
            ? 'Gemini · ' + answer.trace?.model + ' · ' + answer.trace?.latency_ms + ' ms'
            : 'Local search · Nothing sent to Gemini'}
        </small>
      )}
      <small>Policy wording alone cannot confirm your eligibility or payment.</small>
    </>
  )
}

function Lookup({
  policies,
  live,
  adding,
  back,
}: {
  policies: boolean
  live: boolean
  adding: boolean
  back: () => void
}) {
  const [list, setList] = useState<Edition[]>([])
  const [edition, setEdition] = useState('')
  const [text, setText] = useState('')
  const [external, setExternal] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [answer, setAnswer] = useState<Answer>()
  const questionBox = useRef<HTMLTextAreaElement>(null)
  const answerBox = useRef<HTMLElement>(null)
  const [loadingPlans, setLoadingPlans] = useState(policies)
  useEffect(() => {
    if (answer && policies) {
      answerBox.current?.focus({ preventScroll: true })
      answerBox.current?.scrollIntoView({ block: 'nearest' })
    }
  }, [answer, policies])
  function clear() {
    setAnswer(undefined)
    setError('')
    setExternal(false)
  }
  useEffect(() => {
    if (policies)
      request<Edition[]>(root + 'policies')
        .then(setList)
        .catch((e) => setError(e.message))
        .finally(() => setLoadingPlans(false))
  }, [policies])
  async function index(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    clear()
    setBusy(true)
    try {
      const result = await request<{ edition: string }>(root + 'policies', new FormData(form))
      setList(await request<Edition[]>(root + 'policies'))
      setEdition(result.edition)
      form.reset()
      form.closest('details')?.removeAttribute('open')
      requestAnimationFrame(() => questionBox.current?.focus())
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function ask(e: FormEvent) {
    e.preventDefault()
    setAnswer(undefined)
    setError('')
    setBusy(true)
    try {
      const data = await request<Answer>(root + (policies ? 'policy-answer' : 'intent'), {
        question: text,
        mode: external ? 'live' : 'local',
        consent: external,
        ...(policies ? { edition } : {}),
      })
      setAnswer(data)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setExternal(false)
      setBusy(false)
    }
  }
  const selected = list.find((p) => p.id === edition)
  const answered = Boolean(policies && answer && selected)
  return (
    <>
      <div className="rc-heading">
        <div>
          <h1>{policies ? 'Policy library' : 'Understand a question'}</h1>
          <p>
            {policies
              ? 'Ask in your own words. No bill or medical code needed. Leave out names and member IDs.'
              : 'Identify treatments, expense amounts and missing details before you calculate.'}
          </p>
        </div>
      </div>
      {policies && adding && (
        <div className="gc-add">
          <p>
            Upload the policy wording below, then return to select it. Use a public policy PDF without
            patient details.
          </p>
          <button className="outline" onClick={back}>
            Back to my plans
          </button>
        </div>
      )}
      <div className={policies ? 'rc-grid rc-library' : 'rc-grid'}>
        {policies && (
          <div className="card stack rc-choices">
            <h2>
              <span className="rc-step">{selected ? <CheckCircle2 size={18} /> : 1}</span>Choose your
              policy
            </h2>
            {loadingPlans && <p role="status">Loading policy editions…</p>}
            {!loadingPlans && !list.length && !error && <p>Add your policy PDF below to start.</p>}
            {list.map((p) => (
              <button
                className="card rc-edition"
                key={p.id}
                aria-pressed={p.id === edition}
                disabled={busy}
                onClick={() => {
                  clear()
                  setEdition(p.id)
                }}
              >
                <BookOpen size={21} />
                <span>
                  <b>{p.insurer}</b>
                  <span>{p.product}</span>
                  <small>
                    {p.version} · {p.source_url ? 'Public wording' : 'Your upload'}
                  </small>
                </span>
                {p.id === edition ? (
                  <CheckCircle2 size={20} />
                ) : (
                  <span className="rc-radio" aria-hidden="true" />
                )}
              </button>
            ))}
            {selected && (
              <div className="row">
                <a href={root + 'policies/' + edition + '/source'} target="_blank" rel="noreferrer">
                  Read indexed PDF <ArrowUpRight size={15} />
                </a>
                {selected.source_url && (
                  <a href={selected.source_url} target="_blank" rel="noreferrer">
                    Original source <ArrowUpRight size={15} />
                  </a>
                )}
              </div>
            )}
            <details className="rc-upload" open={adding || undefined} style={{ order: adding ? -1 : 0 }}>
              <summary>Add a policy document</summary>
              <form onSubmit={index}>
                <fieldset disabled={busy} className="stack">
                  <p>
                    Copy the insurer, product name and version or UIN from the policy PDF. Use a copy
                    without personal details. It stays on this device.
                  </p>
                  {['Insurer', 'Product', 'Version'].map((k) => (
                    <label key={k}>
                      {k}
                      <input name={k.toLowerCase()} required maxLength={k === 'Version' ? 64 : 120} />
                    </label>
                  ))}
                  <label>
                    Policy PDF · 10 MB, 100 pages
                    <input type="file" name="file" accept=".pdf" required />
                  </label>
                  <button className="primary">{busy ? 'Working…' : 'Add to policy library'}</button>
                </fieldset>
              </form>
            </details>
          </div>
        )}
        <div className="stack rc-question-panel">
          {policies && answer && selected && (
            <section
              ref={answerBox}
              className="card stack rc-result"
              aria-label="Policy answer"
              tabIndex={-1}
              aria-live="polite"
            >
              <div className="rc-asked">
                <span>{text}</span>
                <button
                  type="button"
                  onClick={() => {
                    clear()
                    requestAnimationFrame(() => {
                      questionBox.current?.focus()
                      questionBox.current?.select()
                    })
                  }}
                >
                  Edit question
                </button>
              </div>
              <PolicyAnswer answer={answer} product={selected.product} question={text} />
            </section>
          )}
          <form className="card" onSubmit={ask}>
            <fieldset disabled={busy} className="stack">
              <label>
                {policies ? (
                  <span className="rc-ask-title">
                    {answered ? (
                      'Ask another question'
                    ) : (
                      <>
                        <span className="rc-step" aria-hidden="true">
                          2
                        </span>
                        Your question
                      </>
                    )}
                  </span>
                ) : (
                  'Your question'
                )}
                <textarea
                  required
                  aria-label={policies ? 'Your question' : undefined}
                  ref={questionBox}
                  rows={answered ? 2 : 3}
                  value={answered ? '' : text}
                  placeholder={
                    answered
                      ? 'Write a new question about this plan'
                      : policies
                        ? 'Can the hospital get paid directly?'
                        : undefined
                  }
                  maxLength={500}
                  onChange={(e) => {
                    clear()
                    setText(e.target.value)
                  }}
                />
              </label>
              {policies && !answer && (
                <div className="rc-prompts">
                  <small>Try a question</small>
                  {policyExamples.map((example, i) => (
                    <button
                      type="button"
                      className="rc-example"
                      key={example}
                      aria-label={example}
                      title={example}
                      onClick={() => {
                        clear()
                        setText(example)
                        questionBox.current?.focus()
                      }}
                    >
                      {['Cashless care', 'Reimbursement', 'Waiting periods'][i]}
                    </button>
                  ))}
                </div>
              )}
              {!answered && (
                <>
                  {policies && !live && <small>Local search only. Gemini is off on this server.</small>}
                  {live && (
                    <Consent
                      value={external}
                      onChange={(v) => {
                        clear()
                        setExternal(v)
                      }}
                      what={policies ? 'this question and matching policy passages' : 'this question'}
                    />
                  )}
                  <button className="primary" disabled={(policies && !edition) || !text.trim()}>
                    {external ? <Sparkles size={17} /> : policies ? <BookOpen size={17} /> : null}
                    {busy
                      ? external
                        ? 'Checking with Gemini…'
                        : policies
                          ? 'Finding policy wording…'
                          : 'Working…'
                      : external
                        ? 'Review with Gemini'
                        : policies
                          ? 'Search policy'
                          : 'Analyze question'}
                  </button>
                </>
              )}
            </fieldset>
            {policies && !busy && !answer && (
              <small className="rc-search-note">
                {!selected
                  ? 'Choose a policy to search.'
                  : !text.trim()
                    ? 'Type a question or choose an example.'
                    : external
                      ? 'Only this question and matching passages will be shared.'
                      : 'Local search · Your question stays on this device.'}
              </small>
            )}
          </form>
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
        </div>
        {!policies && (
          <section className="card stack rc-result" aria-live="polite">
            <h2>Question review</h2>
            {!answer ? (
              <p>Ask about a bill or insurance question. Omit names, member IDs and contact details.</p>
            ) : (
              <>
                <Processing trace={answer.trace} />
                {answer.intent && (
                  <>
                    <b>
                      {answer.intent.intents
                        .map((v) => v.toLowerCase().replaceAll('_', ' '))
                        .join(' · ')}
                    </b>
                    {[
                      ...answer.intent.people,
                      ...answer.intent.treatments,
                      ...answer.intent.amounts,
                    ].map((s, i) => (
                      <p key={i}>{s}</p>
                    ))}
                    {answer.intent.clarification.map((s, i) => (
                      <p key={i}>{s}</p>
                    ))}
                  </>
                )}
                {answer.required_information?.map((s, i) => (
                  <small key={i}>{s}</small>
                ))}
              </>
            )}
          </section>
        )}
      </div>
    </>
  )
}

function currentRoute(): Route {
  const key = window.location.hash.slice(1)
  return Object.hasOwn(routes, key) ? (key as Route) : 'home'
}
export function Records() {
  const [live, setLive] = useState(false)
  const [connected, setConnected] = useState(true)
  const [route, setRoute] = useState(currentRoute)
  const [menu, setMenu] = useState(false)
  const tab = routes[route]
  const [adding, setAdding] = useState(false)
  const [visited, setVisited] = useState<Set<Route>>(() => new Set([route]))
  function enter(next: Route, add = false) {
    setAdding(add)
    setMenu(false)
    setRoute(next)
    setVisited((old) => new Set([...old, next]))
    window.scrollTo(0, 0)
  }
  function navigate(next: Route, add = false) {
    if (next !== route) window.history.pushState(null, '', '#' + next)
    enter(next, add)
  }
  useEffect(() => {
    const sync = () => enter(currentRoute())
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  useEffect(() => {
    request<{ live_configured: boolean }>(root + 'status')
      .then((d) => setLive(d.live_configured))
      .catch(() => setConnected(false))
  }, [])
  return (
    <div className="rc-app">
      <header>
        <div className="rc-wrap rc-top">
          <button
            type="button"
            className="brand"
            onClick={() => navigate('home')}
            aria-label="ClaimDesk home"
          >
            <span className="rc-brand-icon">
              <ShieldCheck size={23} />
            </span>
            ClaimDesk
          </button>
          <button
            className="outline as-menu"
            aria-expanded={menu}
            aria-controls="main-nav"
            onClick={() => setMenu(!menu)}
          >
            {menu ? 'Close' : 'Menu'}
          </button>
          <nav id="main-nav" data-expanded={menu} aria-label="Main navigation">
            {(['home', 'group', 'check', 'library', 'calculator', 'question'] as const).map((key) => {
              return (
                <button
                  key={key}
                  aria-current={route === key ? 'page' : undefined}
                  aria-pressed={route === key}
                  onClick={() => navigate(key)}
                >
                  {routes[key]}
                </button>
              )
            })}
          </nav>
          <span
            className="mode"
            title={live ? 'Gemini runs only when you choose it for a request.' : undefined}
          >
            {connected ? (live ? 'Gemini available' : 'Local only') : 'Service unavailable'}
          </span>
        </div>
      </header>
      <main className="rc-wrap">
        {route === 'home' && <Start go={navigate} />}
        {(route === 'hospital' || route === 'paid') && (
          <Assistance mode={route} key={route} go={navigate} />
        )}
        {route === 'settlement' && <Settlement go={navigate} />}
        {route === 'demo' && <ProductDemo go={navigate} />}
        {route === 'group' && <Group go={navigate} />}
        {(['bill', 'rejection'] as const).map(
          (k) =>
            visited.has(k) && (
              <div key={k} hidden={route !== k}>
                <DocumentHelp kind={k} go={navigate} />
              </div>
            ),
        )}
        {visited.has('check') && (
          <div hidden={tab !== 'Check coverage'}>
            <Guided
              live={live}
              visible={tab === 'Check coverage'}
              openLibrary={() => navigate('library', true)}
            />
          </div>
        )}
        <div hidden={tab !== 'Statement calculator'}>
          <EstimateForm live={live} />
          {tab === 'Statement calculator' && <CompareOrders />}
        </div>
        {(tab === 'Question review' || tab === 'Policy library') && (
          <Lookup
            adding={adding}
            back={() => navigate('check')}
            key={tab}
            live={live}
            policies={tab === 'Policy library'}
          />
        )}
      </main>
    </div>
  )
}
