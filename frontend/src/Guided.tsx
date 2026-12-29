import { useEffect, useState, useRef, type FormEvent, type ReactNode } from 'react'
import {
  ArrowRight,
  ArrowLeft,
  Check,
  ShieldCheck,
  FileSearch,
  Plus,
  Trash2,
  FileText,
  ArrowUpRight,
  Download,
  Volume2,
  Info,
  Calculator as CalculatorIcon,
  Stethoscope,
  RotateCcw,
  Printer,
  BookOpen,
  LockKeyhole,
} from 'lucide-react'
import './guided.css'
import { AgentTrail, runAgents, type AgentEvent, type Code } from './AgentTrail'
import { PolicyQuote } from './PolicyQuote'

type Edition = { id: string; insurer: string; product: string; version: string }
type Evidence = { page: number; quote: string; document: string }
type Plan = {
  issuer: string
  source: string
  product?: string
  role: string
  status: string
  deductible_applied?: number
  deductible_before?: number
  copayment?: number
  coinsurance?: number
  normal?: number
  remaining_cover?: number
  oop_relief?: number
  evidence?: Evidence[]
}
type Cost = {
  gross: number
  primary: number
  secondary: number
  eligible: number
  patient: number
  insured: number
}
type RecordData = {
  kind: string
  fields: { field: string; value: string; page: number; quote: string; method: string }[]
}
export type Result = {
  status: string
  mode: string
  plans: Plan[]
  cost?: Cost
  amount: number | null
  treatment: string
  date?: string
  records: RecordData[]
  agents: AgentEvent[]
  codes: Code[]
  letters: { issuer: string; pdf: string }[]
  needed: string[]
  audio?: string
  transcript?: string
  audio_warning?: string
}
const demo = [
  { id: 'cedar', insurer: 'Cedar Health', product: 'Campus plan', version: '2026' },
  { id: 'harbour', insurer: 'Harbour Care', product: 'Campus plan', version: '2026' },
]
const money = (n: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: n % 100 ? 2 : 0,
  }).format(n / 100)
const name = (p: Edition) => p.insurer + ' · ' + p.product
const status: Record<string, [string, string]> = {
  covered: [
    'Covered in this simulation',
    'This treatment is listed in the selected plans for this date. Final payment depends on review.',
  ],
  waiting: [
    'Still in the waiting period',
    'These sample plans cover eligible treatment from 31 January 2026. Check the actual treatment date.',
  ],
  excluded: [
    'Excluded in this simulation',
    'The sample plans exclude cosmetic services. Review the treatment description and policy exclusions.',
  ],
  outside_period: [
    'Outside the plan year',
    'The sample plans apply from 1 January to 31 December 2026. Check your treatment date.',
  ],
  unknown: [
    'Treatment needs review',
    'The sample schedules do not specify a benefit for this treatment. Ask the insurer to confirm coverage.',
  ],
  review: [
    'Insurer confirmation needed',
    'Policy wording alone cannot confirm a personal claim. Check the passages below and ask your insurer about eligibility, waiting periods and available benefits.',
  ],
}
const roleName = (p: Plan, one: boolean) =>
  one
    ? 'Only plan'
    : p.role === 'unknown'
      ? 'Order unconfirmed'
      : ['employee', 'primary'].includes(p.role)
        ? 'Pays first'
        : 'Pays second'
function Payments({
  cost,
  plans,
  groupStatement = false,
}: {
  cost: Cost
  plans: Plan[]
  groupStatement?: boolean
}) {
  const payer = (plan: Plan) =>
    plans.length === 2 && plans[0].issuer === plans[1].issuer
      ? plan.issuer + ' · ' + plan.product
      : plan.issuer
  const rows = [
    [payer(plans[0]), cost.primary],
    ...(plans.length === 2 ? [[payer(plans[1]), cost.secondary]] : []),
    ['Your estimated share', cost.patient],
  ] as [string, number][]
  return (
    <section className="card stack">
      <div className="row">
        <h2>Where the money goes</h2>
        <strong>{money(cost.gross)}</strong>
      </div>
      <div className="gc-bar" aria-hidden="true">
        {rows.map(([label, n], i) => (
          <span key={i} title={label} style={{ flexGrow: n }} />
        ))}
      </div>
      {rows.map(([label, n], i) => (
        <div key={i} className="gc-payment">
          <i />
          <span>{label}</span>
          <b>{money(n)}</b>
        </div>
      ))}
      {cost.gross !== cost.eligible && (
        <p>
          Of the total bill, {money(cost.eligible)} is eligible. Your share includes the charges outside
          that amount.
        </p>
      )}
      {plans.length === 2 && (
        <p>
          After {payer(plans[0])} pays, {payer(plans[1])} can contribute up to the unpaid eligible
          balance. The same expense cannot be paid twice.
        </p>
      )}
      {!groupStatement && (
        <small>
          This estimate follows the reported payment order. It cannot guarantee the lowest possible cost
          or an approved settlement.
        </small>
      )}
    </section>
  )
}
export function Outcome({
  data,
  edit,
  start,
  memberGuide,
  groupStatement = false,
}: {
  data: Result
  edit?: () => void
  start: () => void
  memberGuide?: ReactNode
  groupStatement?: boolean
}) {
  const { cost, plans } = data
  const [title, reason] = status[data.status]
  const simulated = data.mode === 'simulation'
  return (
    <div className="stack">
      <div className="row gc-controls">
        {edit ? (
          <button type="button" className="gc-link" onClick={edit}>
            <ArrowLeft size={16} />
            Edit treatment
          </button>
        ) : (
          <button type="button" className="gc-link" onClick={start}>
            <ArrowLeft size={16} />
            Close sample
          </button>
        )}
        <div className="inline">
          <button type="button" className="outline" onClick={() => window.print()}>
            <Printer size={15} />
            Print report
          </button>
          {edit && (
            <button type="button" className="outline" onClick={start}>
              <RotateCcw size={15} />
              Start over
            </button>
          )}
        </div>
      </div>
      {memberGuide ?? (
        <section
          className={
            'gc-answer ' + (groupStatement ? 'gp-settled' : data.status === 'covered' ? 'positive' : '')
          }
        >
          <div>
            <span className="gc-kicker">
              {data.treatment.toLowerCase() === 'mri' ? 'MRI' : data.treatment}
              {data.date ? ' · ' + data.date : ''}
            </span>
            <h2>{groupStatement ? 'How your bill was split' : title}</h2>
            <p>
              {groupStatement
                ? 'Your share is the bill minus the insurer payment you entered. We haven’t deducted your deposits or payments. Check your hospital receipts to see what’s still due.'
                : reason}
            </p>
          </div>
          {cost && (
            <div className="gc-price">
              <span>Your estimated share</span>
              <strong>{money(cost.patient)}</strong>
              <small>of {money(cost.gross)}</small>
            </div>
          )}
        </section>
      )}
      <details className="sp-checks" open={!edit}>
        <summary>How we checked this</summary>
        <AgentTrail events={data.agents} codes={data.codes} />
      </details>
      <div className="gc-columns">
        <div className="stack">
          {groupStatement && cost && <Payments cost={cost} plans={plans} groupStatement />}
          {!memberGuide &&
            plans.map((p, i) => (
              <section key={i} className="card stack">
                <div className="row">
                  <h2>{p.issuer}</h2>
                  <span className="gc-badge">{roleName(p, plans.length === 1)}</span>
                </div>
                <small>
                  {p.product && p.product + ' · '}
                  {simulated ? 'Campus plan · 2026 · Simulated benefits' : p.source}
                </small>
                {simulated && (
                  <p>
                    {p.role === 'employee'
                      ? 'This is the patient’s own workplace plan.'
                      : 'The patient is covered as a dependent.'}{' '}
                    {plans.length === 2 ? 'The simulation checks the employee plan first.' : ''}
                  </p>
                )}
                {p.normal !== undefined && (
                  <>
                    <div className="gc-stats">
                      {[
                        ['Deductible applied', p.deductible_applied],
                        ['Fixed copay', p.copayment],
                        ['Coinsurance', p.coinsurance],
                        ['Benefit on its own', p.normal],
                      ].map(([label, n]) => (
                        <div key={label}>
                          <small>{label}</small>
                          <strong>{money(Number(n))}</strong>
                        </div>
                      ))}
                    </div>
                    <details>
                      <summary>What do these amounts mean?</summary>
                      <p>
                        The deductible is the part paid before the plan starts sharing costs. The copay
                        is a fixed charge, and coinsurance is a percentage. These are already included in
                        this plan’s calculation.
                      </p>
                      <p>
                        Remaining cover before this bill was {money(p.remaining_cover!)}. The
                        out-of-pocket cap reduced the cost by {money(p.oop_relief!)}. Each plan’s benefit
                        is calculated on the original eligible bill.
                      </p>
                      <small>Sample rules · {p.source}</small>
                    </details>
                  </>
                )}
                {p.evidence?.length === 0 && (
                  <p>
                    No matching passage was found. Ask the insurer to check this treatment. An empty
                    search does not establish exclusion.
                  </p>
                )}
                {p.evidence?.map((e, j) => (
                  <details key={j} open={!groupStatement && j === 0}>
                    <summary>Policy wording · Page {e.page}</summary>
                    {!e.quote.toLowerCase().includes(data.treatment.toLowerCase()) && (
                      <small>
                        This passage does not name the treatment directly. Ask the insurer whether it
                        applies.
                      </small>
                    )}
                    <PolicyQuote quote={e.quote} query={data.treatment} />
                    <a
                      href={'/api/intelligence/policies/' + e.document + '/source#page=' + e.page}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open original page <ArrowUpRight size={14} />
                    </a>
                  </details>
                ))}
              </section>
            ))}
          {data.records.length > 0 && (
            <section className="card stack">
              <h2>Document evidence</h2>
              {data.records.map((r, i) => (
                <details key={i}>
                  <summary>
                    Document {i + 1} · {r.kind.replaceAll('_', ' ')}
                  </summary>
                  {r.fields.map((f, k) => (
                    <p key={k}>
                      {f.quote} · p. {f.page} · {f.method}
                    </p>
                  ))}
                </details>
              ))}
            </section>
          )}
        </div>
        <div className="stack">
          {groupStatement ? (
            <section className="card stack">
              <h2>Does the payment look right?</h2>
              <p>
                Compare the insurer’s statement with your itemised bill. Ask the claims team to explain
                any deductions and check that the hospital credited your deposit.
              </p>
              <small>
                ClaimDesk uses the figures you enter. It cannot see payments in the hospital’s billing
                system.
              </small>
            </section>
          ) : cost ? (
            <Payments cost={cost} plans={plans} />
          ) : (
            !memberGuide && (
              <section className="card stack">
                <h2>What to do next</h2>
                <p>
                  {data.status === 'covered'
                    ? 'Add the hospital estimate or bill amount to see each payment and your share.'
                    : simulated
                      ? 'Check the treatment and date before requesting a cost estimate.'
                      : plans[0].role === 'unknown'
                        ? 'Ask both insurers which plan pays first. Use Edit treatment, then Change plans, to confirm the order before entering payments.'
                        : plans.length === 1
                          ? 'Ask the insurer if your treatment is covered, whether you need approval first and how much they will pay. Use Edit treatment to add the bill and confirmed amounts.'
                          : 'Ask for the eligible amount, confirmed payment order and each plan’s benefit. Enter those amounts under Edit treatment to calculate your share.'}
                </p>
                <button className="outline" type="button" onClick={edit}>
                  Review details <ArrowRight size={16} />
                </button>
              </section>
            )
          )}
          {data.transcript && (
            <section className="card stack">
              <h2 className="inline">
                <Volume2 size={21} />
                Listen to your estimate
              </h2>
              {data.audio ? (
                <>
                  <audio
                    aria-label="Cost summary"
                    controls
                    src={'data:audio/wav;base64,' + data.audio}
                  />
                  <a download="ClaimDesk-summary.wav" href={'data:audio/wav;base64,' + data.audio}>
                    Download audio
                  </a>
                </>
              ) : (
                <small>{data.audio_warning}</small>
              )}
              <details>
                <summary>Read transcript</summary>
                <p>{data.transcript}</p>
              </details>
            </section>
          )}
          {!groupStatement && (!memberGuide || data.letters.length > 0) && (
            <section className="card stack">
              <h2>Pre-authorization</h2>
              {data.letters.length ? (
                <>
                  <p>Check these drafts before sharing them. Nothing has been sent.</p>
                  {data.letters.map((l, i) => (
                    <a
                      key={i}
                      className="gc-file"
                      download={'ClaimDesk-request-' + (i + 1) + '.pdf'}
                      href={'data:application/pdf;base64,' + l.pdf}
                    >
                      <FileText size={18} />
                      {l.issuer} · Draft PDF
                      <Download size={16} />
                    </a>
                  ))}
                </>
              ) : data.needed.length ? (
                <>
                  <p>To prepare a request for the insurer, provide the following details.</p>
                  <ul>
                    {data.needed.map((n) => (
                      <li key={n}>{n}</li>
                    ))}
                  </ul>
                </>
              ) : (
                <p>
                  {simulated
                    ? 'A coverage issue must be resolved before drafting.'
                    : 'For an expense already paid, ask the insurer about reimbursement.'}
                </p>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  )
}
const steps = ['Your plans', 'Treatment & documents', 'Coverage & costs']
const emptyDetails = {
  treatment: '',
  amount: '',
  date: '',
  question: '',
  eligible: '',
  primary: '',
  secondary: '',
}
type ReadRecord = {
  pages: string[]
  issues: string[]
  fields: { field: string; paise: number | null; quote: string; page: number }[]
}
async function localRead(files: File[]): Promise<ReadRecord[]> {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  const r = await fetch('/api/intelligence/documents', { method: 'POST', body: form })
  const data = await r.json()
  if (!r.ok)
    throw Error(
      typeof data.detail === 'string' ? data.detail : 'Unable to read the document. Try a clearer file.',
    )
  return data.records
}
export async function sampleFiles() {
  return Promise.all(
    ['estimate', 'report'].map(async (kind) => {
      const r = await fetch('/api/records/simulation/example/' + kind)
      if (!r.ok) throw Error('Practice documents unavailable.')
      return new File([await r.blob()], 'Fictional ' + kind + '.pdf', { type: 'application/pdf' })
    }),
  )
}
export function AgentExample() {
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState<Result>()
  const [events, setEvents] = useState<AgentEvent[]>([])
  const [error, setError] = useState('')
  const box = useRef<HTMLDivElement>(null)
  async function run() {
    setEvents([])
    setError('')
    setRunning(true)
    requestAnimationFrame(() => box.current?.scrollIntoView({ block: 'start' }))
    try {
      const body = new FormData()
      body.set(
        'request',
        JSON.stringify({
          mode: 'simulation',
          plans: [
            { key: 'cedar', role: 'employee' },
            { key: 'harbour', role: 'dependent' },
          ],
          date: '2026-05-19',
          question: 'What will I pay for knee surgery?',
        }),
      )
      for (const file of await sampleFiles()) body.append('files', file)
      setResult(await runAgents<Result>(body, (e) => setEvents((old) => [...old, e])))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setRunning(false)
    }
  }
  return !running && !result && !error ? (
    <details className="sp-checks">
      <summary>See how the seven agents check a sample case</summary>
      <AgentTrail example={run} />
    </details>
  ) : (
    <div ref={box} className="gc ag-case">
      <div className="gc-head">
        <p>Fictional example · Two sample plans · Hospital estimate and clinical report · 19 May 2026</p>
      </div>
      {result ? (
        <Outcome data={result} start={() => setResult(undefined)} />
      ) : (
        <>
          <AgentTrail events={events} running={running} failed={!!error} />
          {error && (
            <div role="alert" className="alert">
              {error}
              <button onClick={() => setError('')}>Close sample</button>
            </div>
          )}
        </>
      )}
    </div>
  )
}

export function Guided({
  openLibrary,
  visible,
  live,
}: {
  openLibrary: () => void
  visible: boolean
  live: boolean
}) {
  const [step, setStep] = useState(0)
  const [catalog, setCatalog] = useState<Edition[]>([])
  const [loaded, setLoaded] = useState(false)
  const [sim, setSim] = useState(false)
  const [keys, setKeys] = useState([''])
  const [first, setFirst] = useState('')
  const [v, setV] = useState(emptyDetails)
  const [statement, setStatement] = useState(false)
  const [matches, setMatches] = useState<Edition[]>([])
  const [matchNote, setMatchNote] = useState('')
  const [amountNote, setAmountNote] = useState('')
  const schedule = useRef<HTMLInputElement>(null)
  const treatmentBox = useRef<HTMLInputElement>(null)
  const [treatmentIssue, setTreatmentIssue] = useState('')
  const [consent, setConsent] = useState(false)
  const [files, setFiles] = useState<File[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Result>()
  const [events, setEvents] = useState<AgentEvent[]>([])
  const [checking, setChecking] = useState(false)
  const [suggestion, setSuggestion] = useState('')
  const [simRole, setSimRole] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const top = useRef<HTMLHeadingElement>(null)
  const options = sim ? demo : catalog
  const chosen = keys.map((key) => options.find((e) => e.id === key))
  useEffect(() => {
    if (!visible) return
    let current = true
    fetch('/api/intelligence/policies')
      .then((r) => {
        if (!r.ok) throw Error()
        return r.json()
      })
      .then((data) => {
        if (current) setCatalog(data)
      })
      .catch(() => {
        if (current) setError('Cannot load your policies. Check the local server and try again.')
      })
      .finally(() => {
        if (current) setLoaded(true)
      })
    return () => {
      current = false
    }
  }, [visible])
  async function findPlan(f: File) {
    setBusy(true)
    setError('')
    setMatches([])
    setMatchNote('Reading your schedule locally…')
    try {
      const [record] = await localRead([f])
      const tokens = new Set(
        record.pages
          .join(' ')
          .toUpperCase()
          .match(/[A-Z0-9]+/g) ?? [],
      )
      const found = catalog.filter(
        (p) => /^[A-Z0-9]{12,32}$/i.test(p.version) && tokens.has(p.version.toUpperCase()),
      )
      setMatches(found)
      setMatchNote(
        found.length
          ? 'We found a matching product ID. Check the name and version before choosing it.'
          : 'No matching product ID found. Select a policy below or use “My plan isn’t listed” to add the wording.',
      )
    } catch (e) {
      setMatchNote((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function readAmounts() {
    setBusy(true)
    setAmountNote('')
    setError('')
    try {
      const records = await localRead(files)
      const next = { ...v }
      const sources: string[] = []
      for (const key of ['eligible', 'primary', 'secondary'] as const) {
        if (key === 'secondary' && keys.length === 1) continue
        const facts = records.flatMap((r, i) =>
          r.fields.filter((f) => f.field === key).map((f) => ({ ...f, document: i + 1 })),
        )
        if (facts.length !== 1 || facts[0].paise === null || next[key]) continue
        next[key] = (facts[0].paise / 100).toFixed(2)
        sources.push(
          'Document ' + facts[0].document + ', page ' + facts[0].page + ' · ' + facts[0].quote,
        )
      }
      setV(next)
      setAmountNote(
        sources.length
          ? 'Check the entries against the originals. ' + sources.join(' / ')
          : 'No new unambiguous amounts found. Use only figures confirmed by your insurer.',
      )
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  function changeFiles(next: File[]) {
    setTreatmentIssue('')
    setFiles(next)
    setAmountNote('')
    setError('')
    setV({ ...v, eligible: '', primary: '', secondary: '' })
    setStatement(false)
  }
  async function attachExample() {
    setTreatmentIssue('')
    setBusy(true)
    setError('')
    try {
      setFiles(await sampleFiles())
    } catch {
      setError('Practice documents could not be loaded. Try entering a treatment and cost instead.')
    } finally {
      setBusy(false)
    }
  }
  function move(index: number) {
    setTreatmentIssue('')
    setEvents([])
    setStep(index)
    setError('')
    setConsent(false)
    if (index !== 2) setResult(undefined)
    requestAnimationFrame(() => {
      top.current?.focus({ preventScroll: true })
      window.scrollTo(0, 0)
    })
  }
  function reset(simulate = false) {
    setMatches([])
    setMatchNote('')
    setAmountNote('')
    setKeys([''])
    setFirst('')
    setSimRole('')
    setSim(simulate)
    setFiles([])
    setSuggestion('')
    setStatement(false)
    setV(emptyDetails)
    move(0)
  }
  function select(next: string[], paymentOrder = '') {
    setAmountNote('')
    setKeys(next)
    setFirst(paymentOrder)
    setStatement(false)
    setError('')
    setV({ ...v, eligible: '', primary: '', secondary: '' })
  }
  const plans = keys.map((key, i) => ({
    key,
    role: sim
      ? keys.length === 1
        ? simRole
        : String(i) === first
          ? 'employee'
          : 'dependent'
      : keys.length === 1
        ? 'primary'
        : first === 'unknown'
          ? 'unknown'
          : String(i) === first
            ? 'primary'
            : 'secondary',
  }))
  const leading = Number(first || '0')
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    if (step === 0) {
      if (
        chosen.some((p) => !p) ||
        (keys.length === 2 && !first) ||
        (sim && keys.length === 1 && !simRole)
      ) {
        setError('Choose the plan and how it covers the patient.')
        return
      }
      move(1)
      return
    }
    if (!files.length && !v.treatment.trim() && !v.question.trim()) {
      setTreatmentIssue(
        'Enter a treatment name or ask about a procedure. No bill or medical code is needed.',
      )
      setError('')
      setEvents([])
      treatmentBox.current?.focus()
      return
    }
    setTreatmentIssue('')
    setBusy(true)
    setError('')
    setResult(undefined)
    setEvents([])
    setChecking(true)
    window.scrollTo(0, 0)
    setConsent(false)
    try {
      const body = new FormData()
      body.set(
        'request',
        JSON.stringify({
          mode: sim ? 'simulation' : 'personal',
          plans,
          treatment: v.treatment,
          date: v.date || null,
          amount: v.amount,
          question: v.question,
          statement: statement
            ? {
                eligible: v.eligible,
                primary: v.primary,
                secondary: keys.length === 2 ? v.secondary : '',
                confirmed: true,
              }
            : null,
        }),
      )
      files.forEach((f) => body.append('files', f))
      setResult(await runAgents<Result>(body, (e) => setEvents((old) => [...old, e])))
      move(2)
    } catch (e) {
      const reason = (e as Error).message
      if (reason.startsWith('Enter the treatment name')) {
        setTreatmentIssue(
          'We couldn’t identify the treatment. Type its name here, for example MRI or knee replacement.',
        )
        setEvents([])
        requestAnimationFrame(() => treatmentBox.current?.focus())
      } else setError(reason)
    } finally {
      setChecking(false)
      setBusy(false)
    }
  }
  async function readQuestion() {
    if (!consent || !v.question.trim()) return
    setBusy(true)
    setSuggestion('')
    setConsent(false)
    setError('')
    try {
      const r = await fetch('/api/intelligence/intent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: v.question, mode: 'live', consent: true }),
      })
      const data = await r.json()
      if (!r.ok) throw Error(data.detail || 'Question review failed.')
      setSuggestion(
        data.intent.treatments.length === 1
          ? data.intent.treatments[0]
          : 'Enter one treatment in the treatment name field above.',
      )
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  const bind = (field: keyof typeof emptyDetails) => ({
    value: v[field],
    onChange: (e: { target: { value: string } }) => {
      setV({ ...v, [field]: e.target.value })
      if (field === 'question' || field === 'treatment') setTreatmentIssue('')
      setError('')
      setConsent(false)
      if (field === 'question') setSuggestion('')
    },
  })
  return (
    <section className="gc">
      <div className="gc-head">
        <div>
          <h1 tabIndex={-1} ref={top}>
            {['Can I claim this treatment?', 'What treatment do you need?', 'Your coverage check'][step]}
          </h1>
          <p>
            {
              [
                'Choose the plan covering this person. You can check a treatment without a bill.',
                'Enter one treatment in your own words or attach a hospital record. No medical code needed.',
                'Review what each plan says and what still needs confirmation.',
              ][step]
            }
          </p>
        </div>
        {step !== 2 && (
          <button type="button" className="gc-link" disabled={busy} onClick={() => reset()}>
            <RotateCcw size={15} />
            Start over
          </button>
        )}
      </div>
      <ol className="gc-steps">
        {steps.map((label, i) => (
          <li
            key={label}
            aria-current={i === step ? 'step' : undefined}
            className={step >= i ? 'done' : ''}
          >
            <span>{step > i ? <Check size={16} /> : i + 1}</span>
            {label}
          </li>
        ))}
      </ol>
      {(checking || (error && events.length > 0)) && (
        <div className="ag-progress">
          <AgentTrail events={events} running={checking} failed={!!error} />
          {error && (
            <div role="alert" className="alert">
              {error}
            </div>
          )}
        </div>
      )}
      {step === 2 && result ? (
        <Outcome data={result} start={() => reset()} edit={() => move(1)} />
      ) : (
        <div className="gc-columns">
          <form
            className={step === 0 ? 'card gc-plan-form' : 'card'}
            onSubmit={submit}
            autoComplete="off"
          >
            <fieldset disabled={busy} className="stack">
              {step === 0 ? (
                <>
                  <div className="gc-mode">
                    {['My policies', 'Try sample plans'].map((label, i) => (
                      <button
                        key={label}
                        type="button"
                        aria-pressed={sim === !!i}
                        onClick={() => {
                          if (sim !== !!i) reset(!!i)
                        }}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                  <div>
                    <h2>Which plan do you have?</h2>
                    <p>
                      {sim
                        ? 'Use fictional records only. Choose a sample insurance plan to try a full cost calculation.'
                        : 'Match the name and product ID on your policy schedule.'}
                    </p>
                  </div>
                  {keys.map((key, i) => (
                    <div className="gc-choice" key={i}>
                      <div className="row">
                        <label htmlFor={'plan-' + i}>Health plan {i + 1}</label>
                        {i === 1 && (
                          <button className="gc-link" type="button" onClick={() => select([keys[0]])}>
                            <Trash2 size={15} />
                            Remove
                          </button>
                        )}
                      </div>
                      <select
                        id={'plan-' + i}
                        required
                        value={key}
                        onChange={(e) => select(keys.map((k, j) => (i === j ? e.target.value : k)))}
                      >
                        <option value="">
                          {loaded || sim ? 'Select insurer and plan' : 'Loading policies…'}
                        </option>
                        {options.map((o) => (
                          <option key={o.id} disabled={keys.includes(o.id) && key !== o.id} value={o.id}>
                            {name(o)}
                            {sim ? '' : ' · ' + o.version}
                          </option>
                        ))}
                      </select>
                      {chosen[i] && !sim && (
                        <small>
                          Match the product ID (UIN) on your schedule to <b>{chosen[i]?.version}</b>.{' '}
                          <a
                            href={'/api/intelligence/policies/' + key + '/source'}
                            target="_blank"
                            rel="noreferrer"
                          >
                            View wording <ArrowUpRight size={13} />
                          </a>
                        </small>
                      )}
                    </div>
                  ))}
                  {!sim && catalog.length > 0 && (
                    <details className="sp-match">
                      <summary>
                        <FileSearch size={17} />
                        Find my plan from a document
                      </summary>
                      <input
                        ref={schedule}
                        hidden
                        type="file"
                        accept=".pdf,.png,.jpg,.jpeg"
                        aria-label="Find a plan from a schedule"
                        onChange={(e) => {
                          const f = e.target.files?.[0]
                          e.target.value = ''
                          if (f) findPlan(f)
                        }}
                      />
                      <button
                        className="gc-link"
                        type="button"
                        onClick={() => schedule.current?.click()}
                      >
                        <FileSearch size={18} />
                        Choose a document
                      </button>
                      <small>
                        Optional · Upload the page showing your product ID. PDF, JPG or PNG, up to 5 MB
                        and 6 pages.
                      </small>
                      {matchNote && <p role="status">{matchNote}</p>}
                      {matches.map((p) => (
                        <button
                          key={p.id}
                          className="outline"
                          disabled={keys.includes(p.id) || keys.filter(Boolean).length === 2}
                          type="button"
                          onClick={() => {
                            select([...keys.filter(Boolean), p.id])
                            setMatchNote('Plan selected. Check the version above.')
                            setMatches([])
                          }}
                        >
                          Use {name(p)} · {p.version}
                        </button>
                      ))}
                    </details>
                  )}
                  <div className="row gc-links">
                    {keys.length === 1 && (
                      <button className="gc-link" type="button" onClick={() => select([...keys, ''])}>
                        <Plus size={17} />
                        Add a second plan
                      </button>
                    )}
                    {!sim && (
                      <button className="gc-link" type="button" onClick={openLibrary}>
                        My plan isn’t listed
                      </button>
                    )}
                  </div>
                  {sim && keys.length === 1 && (
                    <label>
                      How is the patient covered?
                      <select required value={simRole} onChange={(e) => setSimRole(e.target.value)}>
                        <option value="">Choose a relationship</option>
                        <option value="employee">Through their own employer</option>
                        <option value="dependent">As a family member</option>
                      </select>
                    </label>
                  )}
                  {keys.length === 2 && chosen.every(Boolean) && (
                    <label>
                      {sim
                        ? 'Which is the patient’s own employer plan?'
                        : 'Which plan did your insurers confirm pays first?'}
                      <select required value={first} onChange={(e) => select(keys, e.target.value)}>
                        <option value="">Choose a plan</option>
                        {chosen.map((p, i) => (
                          <option key={i} value={i}>
                            {name(p!)}
                          </option>
                        ))}
                        {!sim && <option value="unknown">I haven’t confirmed the order</option>}
                      </select>
                      <small>
                        {sim
                          ? 'In this example, the other plan covers the patient as a dependent.'
                          : 'If you are unsure, check both policies without calculating payments.'}
                      </small>
                    </label>
                  )}
                </>
              ) : (
                <>
                  <div className="row">
                    <h2>Treatment details</h2>
                    <button className="gc-link" type="button" onClick={() => move(0)}>
                      <ArrowLeft size={15} />
                      Change plans
                    </button>
                  </div>
                  <label>
                    Treatment name
                    <input
                      ref={treatmentBox}
                      aria-invalid={!!treatmentIssue}
                      aria-describedby={treatmentIssue ? 'treatment-problem' : undefined}
                      list={sim ? 'gc-treatments' : undefined}
                      maxLength={120}
                      placeholder="For example, MRI or knee replacement"
                      {...bind('treatment')}
                    />
                  </label>
                  <datalist id="gc-treatments">
                    {[
                      'MRI',
                      'Knee surgery',
                      'Physiotherapy',
                      'ACL reconstruction',
                      'Cataract surgery',
                      'Hip replacement',
                      'Cosmetic surgery',
                    ].map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </datalist>
                  {treatmentIssue && (
                    <p className="gc-field-error" role="alert" id="treatment-problem">
                      {treatmentIssue}
                    </p>
                  )}
                  <label>
                    Your question (optional)
                    <textarea
                      rows={2}
                      maxLength={500}
                      placeholder="For example, is there a waiting period?"
                      {...bind('question')}
                    />
                  </label>
                  {live && v.question.trim() && (
                    <details>
                      <summary>Get help identifying the treatment with Gemini</summary>
                      <label className="gc-confirm">
                        <input
                          type="checkbox"
                          checked={consent}
                          onChange={(e) => setConsent(e.target.checked)}
                        />
                        Send only my question to Gemini for this review. Charges may apply.
                      </label>
                      <button
                        className="outline"
                        disabled={!consent}
                        type="button"
                        onClick={readQuestion}
                      >
                        Review question
                      </button>
                      {suggestion && (
                        <p>
                          {suggestion}
                          {v.question.toLowerCase().includes(suggestion.toLowerCase()) && (
                            <button
                              type="button"
                              className="gc-link"
                              onClick={() => setV({ ...v, treatment: suggestion })}
                            >
                              Use this treatment
                            </button>
                          )}
                        </p>
                      )}
                    </details>
                  )}
                  <div
                    className="gc-drop"
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault()
                      if (!busy) changeFiles(Array.from(e.dataTransfer.files))
                    }}
                  >
                    <input
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png"
                      multiple
                      hidden
                      ref={input}
                      aria-label="Medical documents"
                      onChange={(e) => changeFiles(Array.from(e.target.files || []))}
                    />
                    <button type="button" onClick={() => input.current?.click()}>
                      <FileSearch size={25} />{' '}
                      {files.length ? 'Replace documents' : 'Attach a bill, scan or hospital estimate'}
                    </button>
                    <small>Optional · PDF, JPG or PNG · 3 files, 5 MB each · 6 pages total</small>
                    {files.map((f, i) => (
                      <div key={i} className="row">
                        <span>{f.name}</span>
                        <button
                          type="button"
                          aria-label={'Remove ' + f.name}
                          onClick={() => {
                            changeFiles(files.filter((x) => x !== f))
                            if (input.current) input.current.value = ''
                          }}
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    ))}
                  </div>
                  {sim && !files.length && (
                    <div className="gc-example">
                      <button type="button" className="gc-link" onClick={attachExample}>
                        <FileText size={16} />
                        Use a fictional estimate and report
                      </button>
                      <small>
                        Try a knee surgery check. Pick a treatment date in 2026 and leave the name and
                        cost blank. We’ll read them from the two PDFs.
                      </small>
                    </div>
                  )}
                  <div className="pair">
                    <label>
                      Treatment date
                      <input type="date" {...bind('date')} required={sim && !files.length} />
                    </label>
                    <label>
                      Hospital cost (₹)
                      <input
                        inputMode="decimal"
                        placeholder="If known"
                        maxLength={32}
                        {...bind('amount')}
                      />
                    </label>
                  </div>
                  <small>
                    {sim
                      ? 'The sample plan year is 2026. We need the treatment date to check the waiting period.'
                      : 'The date helps prepare request letters. Your hospital cost is separate from the amount your policy considers eligible.'}
                  </small>
                  {!sim && first !== 'unknown' && (
                    <div className="gc-statement stack">
                      <label className="gc-confirm">
                        <input
                          type="checkbox"
                          checked={statement}
                          onChange={(e) => setStatement(e.target.checked)}
                        />
                        I have confirmed benefit amounts and want a cost estimate.
                      </label>
                      {statement && (
                        <>
                          {files.length > 0 && (
                            <div className="sp-match">
                              <button type="button" className="gc-link" onClick={readAmounts}>
                                <FileSearch size={17} />
                                Read benefit amounts from my attachments
                              </button>
                              <small role="status">
                                {amountNote ||
                                  'We fill only empty fields with clearly labelled amounts. Review each one before continuing.'}
                              </small>
                            </div>
                          )}
                          <label>
                            Amount the policy considers eligible (₹)
                            <input required {...bind('eligible')} />
                          </label>
                          <label>
                            Payment from {chosen[leading]?.insurer} (₹)
                            <input required {...bind('primary')} />
                          </label>
                          {keys.length === 2 && (
                            <label>
                              What {chosen[1 - leading]?.insurer} would pay on its own (₹)
                              <input required {...bind('secondary')} />
                            </label>
                          )}
                          <small>
                            Include the full hospital cost above. Use insurer statements. These amounts
                            should already reflect deductibles and remaining limits.
                          </small>
                        </>
                      )}
                    </div>
                  )}
                </>
              )}
              {error && !events.length && (
                <div className="alert" role="alert">
                  {error}
                </div>
              )}
              <button type="submit" className="primary">
                {busy ? 'Checking…' : step === 0 ? 'Continue to treatment' : 'Check coverage'}{' '}
                <ArrowRight size={17} />
              </button>
            </fieldset>
          </form>
          <aside className="stack">
            <section className="gc-help card stack">
              <div className="gc-icon">{step ? <Stethoscope /> : <ShieldCheck />}</div>
              <h2>{step ? 'Your selected plans' : 'Why do we ask?'}</h2>
              {!step ? (
                <>
                  <p>
                    {sim
                      ? 'Test the full process using sample insurance terms. These amounts do not describe your real benefits.'
                      : 'The same insurer can offer different coverage for the same treatment. Choosing your exact plan lets us check the right document.'}
                  </p>
                  <div className="gc-tip">
                    <BookOpen />
                    <div>
                      <b>{sim ? 'See who pays first' : 'Check the wording'}</b>
                      <p>
                        {sim
                          ? 'The patient’s workplace plan pays first. The family plan can help with the rest.'
                          : 'We show relevant pages and what to ask your insurer.'}
                      </p>
                    </div>
                  </div>
                  <div className="gc-tip">
                    <CalculatorIcon />
                    <div>
                      <b>{sim ? 'See your share' : 'When can I see a cost breakdown?'}</b>
                      <p>
                        {sim
                          ? 'Enter a cost to see deductibles, payments and your share.'
                          : 'You’ll need confirmed amounts from your insurer. For an example with costs, select Try sample plans.'}
                      </p>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  {chosen.map((p, i) => (
                    <div key={i}>
                      <b>{p && name(p)}</b>
                      <p>
                        {sim
                          ? plans[i].role === 'employee'
                            ? 'Employee plan'
                            : 'Family plan'
                          : first === 'unknown'
                            ? 'Order unconfirmed'
                            : keys.length === 1
                              ? 'Only plan'
                              : i === leading
                                ? 'Primary plan'
                                : 'Secondary plan'}
                      </p>
                    </div>
                  ))}
                  <div className="gc-tip">
                    <Info />
                    <div>
                      <b>Don’t have paperwork yet?</b>
                      <p>
                        {sim
                          ? 'Enter a treatment and a date in 2026. Add a cost to see the sample calculation.'
                          : 'Start with a treatment name or include it in your question. Leave the cost blank if you don’t know it.'}
                      </p>
                    </div>
                  </div>
                  <details>
                    <summary>Need a request letter?</summary>
                    <div>
                      <p>
                        Attach a named invoice or estimate and a clinical report showing the treatment
                        and findings. Add the treatment date. You can review each draft before sharing
                        it.
                      </p>
                    </div>
                  </details>
                  {sim && (
                    <small>
                      Simulation only · Use fictional documents. The sample plans cover selected
                      treatments in 2026.
                    </small>
                  )}
                </>
              )}
            </section>
            <div className="gc-note">
              <LockKeyhole size={16} />
              <span>Files stay on this device for this check. ClaimDesk never submits a claim.</span>
            </div>
          </aside>
        </div>
      )}
    </section>
  )
}
