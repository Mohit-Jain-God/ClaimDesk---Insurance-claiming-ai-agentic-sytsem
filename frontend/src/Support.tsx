import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ArrowRight,
  ArrowLeft,
  Stethoscope,
  ReceiptText,
  FileSearch,
  BookOpen,
  Building2,
  ShieldCheck,
  Files,
  UploadCloud,
  FileText,
  Printer,
  LockKeyhole,
  Download,
  Calculator,
  ScanLine,
  X,
} from 'lucide-react'
import './support.css'
import { Assistance } from './Assistance'
import { AgentExample } from './Guided'

export const routes = {
  home: 'Home',
  hospital: 'Hospital guidance',
  paid: 'Reimbursement',
  settlement: 'Reconcile payments',
  demo: 'Explore demo',
  group: 'Group insurance',
  check: 'Check coverage',
  bill: 'Check a bill',
  rejection: 'Review an insurer message',
  library: 'Policy library',
  calculator: 'Statement calculator',
  question: 'Question review',
}
export type Route = keyof typeof routes
export type Go = (route: Route) => void
const tasks = [
  {
    key: 'hospital',
    icon: ShieldCheck,
    title: 'I’m at the hospital now',
    body: 'Get cashless help or follow up on a request. No upload needed.',
    action: 'Get help now',
  },
  {
    key: 'bill',
    icon: ReceiptText,
    title: 'I have a hospital bill',
    body: 'Check the balance after payments and spot charges worth asking about.',
    action: 'Check my bill',
  },
  {
    key: 'check',
    icon: Stethoscope,
    title: 'I’m planning treatment',
    body: 'Check a procedure against one or two plans before you book.',
    action: 'Check coverage',
  },
  {
    key: 'rejection',
    icon: FileSearch,
    title: 'My claim was rejected or delayed',
    body: 'I heard from my insurer and need to understand the reason or reply.',
    action: 'Review my letter',
  },
  {
    key: 'paid',
    icon: Files,
    title: 'I’ve already paid',
    body: 'Get the documents ready for reimbursement or check a settlement.',
    action: 'Prepare my records',
  },
  {
    key: 'library',
    icon: BookOpen,
    title: 'I have a policy question',
    body: 'Find the original clause and see what you still need to confirm.',
    action: 'Find a clause',
  },
] as const
export function Start({ go }: { go: Go }) {
  return (
    <section className="sp-home">
      <div className="sp-welcome">
        <div>
          <span className="sp-eyebrow">
            <ShieldCheck size={18} /> Health insurance
          </span>
          <h1>What do you need help with?</h1>
          <p>
            Ask what your plan covers or sign in to check your workplace benefits. You can start without
            a bill.
          </p>
          <div className="sp-start">
            <button onClick={() => go('library')}>
              <BookOpen size={18} />
              Ask about a policy
              <ArrowRight size={17} />
            </button>
            <button className="gp-entry" onClick={() => go('group')}>
              <Building2 size={18} />
              Workplace sign-in
            </button>
          </div>
        </div>
        <img src="/illustration.svg" alt="" />
      </div>
      <Assistance go={go} mode="home" />
      <div className="sp-tasks">
        {tasks.map(({ key, title, body, action, icon: Icon }) => (
          <button key={key} className={'sp-tile sp-' + key} onClick={() => go(key)}>
            <span className="sp-symbol">
              <Icon size={26} />
            </span>
            <strong>{title}</strong>
            <span>{body}</span>
            <b>
              {action}
              <ArrowRight size={18} />
            </b>
          </button>
        ))}
      </div>
      <div className="row">
        <h2>Other tools</h2>
        <button className="outline" onClick={() => go('demo')}>
          Explore demo <ArrowRight size={16} />
        </button>
      </div>
      <div className="sp-more">
        {(
          [
            {
              key: 'calculator',
              icon: Calculator,
              title: 'Split costs between two plans',
              text: 'Use confirmed amounts from your statements.',
            },
            {
              key: 'question',
              icon: Files,
              title: 'Review a question',
              text: 'Find details missing from your question.',
            },
          ] as const
        ).map(({ key, icon: Icon, title, text }) => (
          <button key={key} onClick={() => go(key)}>
            <Icon size={21} />
            <span>
              <b>{title}</b>
              <small>{text}</small>
            </span>
          </button>
        ))}
        <AgentExample />
      </div>
      <p className="sp-local">
        <LockKeyhole size={16} />
        Use fictional records only. Nothing is submitted to a hospital or insurer.
      </p>
    </section>
  )
}
type Source = { quote: string; field?: string; page?: number; document?: number; method?: string }
type Letter = {
  notice: 'cashless' | 'documents' | 'denial' | 'unclear'
  deadlines: (Source & { date: string })[]
  draft: string
  questions: string[]
  reasons: Source[]
}
type Report = {
  review_fields?: Record<
    string,
    {
      original: string
      value: string
      paise: number | null
      page: number
      document: number
      method: string
      quote: string
      status: string
    }
  >
  figures: Record<string, number>
  held: boolean
  checks: string[]
  differences: { label: string; amount: number; shown: number; expected: number }[]
  duplicates: { count: number; quote: string; pages: number[] }[]
  issues: string[]
  sources: Source[]
  balance: {
    status: 'held' | 'incomplete' | 'pending' | 'difference' | 'matched' | 'calculated'
    remaining: number | null
  }
  notice_review: Letter | null
}
const labels: Record<string, string> = {
  net: 'Bill total',
  receipts: 'Total receipts',
  gross: 'Subtotal',
  advance: 'Deposit or advance',
  posted: 'Insurer payment received',
  authorized: 'Approval only · not deducted',
  asked: 'Amount you entered',
  tax: 'Tax',
  discount: 'Discount',
  outstanding: 'Balance shown',
}
const money = (n: number) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(n / 100)
function BillResult({ report: r }: { report: Report }) {
  const { status, remaining } = r.balance
  const amount = remaining === null ? '' : money(remaining)
  const matched = status === 'matched'
  const title = {
    held: 'We can’t safely combine these figures',
    incomplete: 'More information is needed to check the balance',
    pending: 'Approval found. Payment still needs confirmation.',
    difference: 'The requested balance doesn’t add up',
    matched: 'The balance matches the recorded payments',
    calculated: 'Balance after recorded payments',
  }[status]
  const issue = r.differences[0]
  const questions = {
    held: 'Could you give me one final statement for this visit with the bill total, deposits, refunds and insurer credits listed separately?',
    incomplete:
      'Could you show the final bill before deposits, each payment received and the balance due?',
    pending:
      'Has the insurer payment reached the hospital? Please show the amount posted, the date and the updated balance.',
    difference:
      'Could you explain the difference between the requested amount and the recorded charges and payments?',
    matched:
      'Could you confirm that ' +
      amount +
      ' is the final balance and that all payments and adjustments are included?',
    calculated:
      'The recorded payments leave ' +
      amount +
      '. Can you confirm the final balance and any other adjustments?',
  }
  const [question, setQuestion] = useState(
    [
      questions[status],
      issue &&
        'For “' +
          issue.label.split(' · ')[0] +
          '” I see ' +
          money(issue.shown) +
          ' but the figures give ' +
          money(issue.expected) +
          '. Can you explain the difference?',
      r.duplicates.length > 0 && 'Please show the service dates and times for the repeated charges.',
    ]
      .filter(Boolean)
      .join(' '),
  )
  return (
    <>
      <section
        className={'sp-total stack ' + (matched && !issue && !r.duplicates.length ? 'sp-ok' : '')}
      >
        <h2>{title}</h2>
        {r.sources.some((s) => s.method === 'Manual') && (
          <b>Based on the figures you entered. The document was not verified.</b>
        )}
        {r.sources.some((s) => s.method === 'OCR') && (
          <b>Read from a scan. Check each digit against the original.</b>
        )}
        {status === 'difference' && (
          <p>Here’s what remains after the recorded payments. Ask the desk to explain the difference.</p>
        )}
        {(r.duplicates.length > 0 ||
          r.differences.some((d) => !['Amount requested', 'Balance on bill'].includes(d.label))) && (
          <b>Check the flagged charges in Bill details below.</b>
        )}
        {remaining !== null && (
          <>
            <strong>{amount}</strong>
            <p>
              Bill {money(r.figures.net)}{' '}
              {r.figures.receipts !== undefined && <> − total receipts {money(r.figures.receipts)}</>}
              {r.figures.advance !== undefined && <> − deposit {money(r.figures.advance)}</>}
              {r.figures.posted !== undefined && (
                <> − insurer payment received {money(r.figures.posted)}</>
              )}
            </p>
            <small>
              This checks the recorded amounts only. Confirm the final balance with the hospital before
              paying.
            </small>
          </>
        )}
        {status === 'pending' && (
          <p>
            The insurer approved an amount, but we couldn’t find a hospital credit. We’ve left the
            balance open.
          </p>
        )}
        {status === 'incomplete' && (
          <p>
            We couldn’t find a clear bill total and payment. If you see two totals above “Outstanding
            Amount”, check the printed figures separately.
          </p>
        )}
        {status === 'held' && <p>{r.issues[0]}</p>}
      </section>
      <section className="card stack">
        <h2>Ask the hospital billing desk</h2>
        <textarea
          aria-label="Question for billing desk"
          rows={4}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <div className="sp-paper">{question}</div>
        <small>Edit this question and take it with you. Nothing is sent.</small>
      </section>
      <section className="card stack">
        <h2>Bill details</h2>
        {r.held ? (
          <p>
            Some entries are repeated, conflicting or unclear. Check the original or ask the hospital for
            a clearer itemised statement.
          </p>
        ) : (
          <>
            {Object.keys(r.figures).length > 0 && (
              <div className="gc-stats">
                {Object.entries(r.figures).map(([k, v]) => (
                  <div key={k}>
                    <small>{labels[k]}</small>
                    <strong>{money(v)}</strong>
                  </div>
                ))}
              </div>
            )}
            {r.differences.map((d, i) => (
              <div key={i} className="sp-flag">
                <b>
                  {d.label} · {money(d.amount)} difference
                </b>
                <p>
                  {d.label === 'Amount requested' ? 'You entered' : 'The bill shows'} {money(d.shown)}.
                  The readable figures add up to {money(d.expected)}. Ask about missing rows or
                  adjustments.
                </p>
              </div>
            ))}
            {r.duplicates.map((d, i) => (
              <div key={i} className="sp-flag">
                <b>Possible repeat · {d.count} rows</b>
                <blockquote>{d.quote}</blockquote>
                <p>
                  Pages {d.pages.join(', ')}. Ask for the service date and time for each entry. Repeated
                  treatment can be legitimate.
                </p>
              </div>
            ))}
            {!r.checks.length && status === 'incomplete' && (
              <p>
                A total by itself isn’t enough. Ask for an itemised bill with quantities, unit prices,
                subtotal, tax, discounts and any advance.
              </p>
            )}
            {!!r.checks.length && (
              <details>
                <summary>Calculations checked ({r.checks.length})</summary>
                <ul>
                  {r.checks.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </details>
            )}
          </>
        )}
        {!!r.issues.length && (
          <div>
            <b>Confirm on the original</b>
            <ul>
              {r.issues.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
        )}
        <small>
          Only readable, labelled amounts and supported rows are checked. Missing tax or discount lines
          count as zero for this comparison. A difference is a question for the hospital, not a confirmed
          overcharge.
        </small>
      </section>
    </>
  )
}
function LetterResult({ report: r, go, pasted }: { report: Letter; go: Go; pasted: boolean }) {
  const [draft, setDraft] = useState(r.draft)
  return (
    <>
      <section className="card stack">
        <h2>
          {
            {
              documents: 'The insurer appears to need documents',
              cashless: 'The cashless request appears to have been declined',
              denial: 'The letter appears to describe a claim denial',
              unclear: 'The decision is unclear',
            }[r.notice]
          }
        </h2>
        <p>
          {
            {
              documents: 'Confirm which records to send and where to send them.',
              cashless: 'Ask separately about reimbursement and keep the original bills.',
              denial: 'Check the stated reason against your policy before asking for review.',
              unclear: 'Ask for written confirmation of the status before preparing a response.',
            }[r.notice]
          }
        </p>
        {r.deadlines.map((d, i) => (
          <div className="sp-flag" key={i}>
            <b>Timing mentioned · {d.date}</b>
            <blockquote>{d.quote}</blockquote>
            <small>
              {pasted ? 'From your text' : 'Page ' + d.page} · Confirm the deadline and start date with
              the insurer.
            </small>
          </div>
        ))}
        {r.reasons.length ? (
          <>
            {r.reasons.map((s, i) => (
              <div key={i}>
                <small>{pasted ? 'From your text' : 'Page ' + s.page}</small>
                <blockquote>{s.quote}</blockquote>
              </div>
            ))}
            <p>
              Check these excerpts against the full decision. Only the insurer can confirm its
              interpretation.
            </p>
          </>
        ) : (
          <p>Try including the paragraph with the request or decision.</p>
        )}
        <h2>Questions to ask</h2>
        <ul>
          {r.questions.map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ul>
        <button className="gc-link" onClick={() => go('library')}>
          <BookOpen size={17} />
          Check a clause in my policy <ArrowRight size={16} />
        </button>
      </section>
      {r.draft && (
        <section className="card stack">
          <h2>
            {r.notice === 'denial'
              ? 'Request a review'
              : r.notice === 'cashless'
                ? 'Ask about reimbursement'
                : 'Reply about missing documents'}
          </h2>
          <p>
            Edit the draft and replace the bracketed details. Check any deadlines in the original letter.
            Nothing is sent automatically.
          </p>
          <textarea
            aria-label="Review request draft"
            rows={15}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
          />
          <div className="sp-paper">{draft}</div>
          <button
            className="outline"
            disabled={!draft.trim()}
            onClick={() => {
              const url = URL.createObjectURL(new Blob([draft], { type: 'text/plain;charset=utf-8' }))
              const a = document.createElement('a')
              a.href = url
              a.download = 'ClaimDesk-review-draft.txt'
              a.click()
              setTimeout(() => URL.revokeObjectURL(url), 1000)
            }}
          >
            <Download size={16} />
            Download my draft
          </button>
        </section>
      )}
    </>
  )
}
function ScanPreview({ file }: { file: File }) {
  const [url, setUrl] = useState('')
  const preview = useRef<HTMLDivElement>(null)
  const [zoom, setZoom] = useState(false)
  useEffect(() => {
    const source = URL.createObjectURL(file)
    setUrl(source)
    return () => URL.revokeObjectURL(source)
  }, [file])
  useEffect(() => {
    const el = preview.current
    if (el) {
      el.scrollTop = el.scrollHeight
      el.scrollLeft = el.scrollWidth
    }
  }, [zoom])
  return (
    <section className="card stack sp-preview">
      <div className="row">
        <h2>Original scan</h2>
        <button type="button" className="gc-link" onClick={() => setZoom(!zoom)}>
          {zoom ? 'Fit width' : 'Enlarge'}
        </button>
      </div>
      <div ref={preview} tabIndex={0} aria-label="Scrollable bill image">
        {url && (
          <img
            src={url}
            alt="Your bill"
            style={{ width: zoom ? '160%' : '100%' }}
            onLoad={() => {
              const el = preview.current
              if (el) el.scrollTop = el.scrollHeight
            }}
          />
        )}
      </div>
      <small>Scroll to check the right-hand amount column.</small>
    </section>
  )
}

export function DocumentHelp({
  kind,
  go,
  example = '',
}: {
  kind: 'bill' | 'rejection'
  go: Go
  example?: string
}) {
  const bill = kind === 'bill'
  const [files, setFiles] = useState<File[]>([])
  const [asked, setAsked] = useState('')
  const [manual, setManual] = useState(false)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [scanHelp, setScanHelp] = useState(false)
  const [totals, setTotals] = useState({ bill_total: '', receipt_total: '', balance_shown: '' })
  const scan =
    bill &&
    files.length === 1 &&
    ['image/jpeg', 'image/png'].includes(files[0].type) &&
    files[0].size <= 5 * 1024 ** 2
  const [confirmed, setConfirmed] = useState(false)
  const [text, setText] = useState(example)
  const [paste, setPaste] = useState(!!example)
  const [result, setResult] = useState<Report | Letter>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const picker = useRef<HTMLInputElement>(null)
  const answer = useRef<HTMLDivElement>(null)
  const letter = useRef<HTMLElement>(null)
  useEffect(() => {
    if (result) answer.current?.focus()
  }, [result])
  function clear() {
    setScanHelp(false)
    setResult(undefined)
    setError('')
  }
  function choose(next: File[]) {
    setEdits({})
    clear()
    setConfirmed(false)
    setManual(false)
    setTotals({ bill_total: '', receipt_total: '', balance_shown: '' })
    if (next.length > (bill ? 3 : 1)) setError('Use one bill and up to two supporting files.')
    else setFiles(next)
    if (picker.current) picker.current.value = ''
  }
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    clear()
    if (!manual && (paste ? !text.trim() : !files.length)) {
      setError(
        paste
          ? 'Paste the part of the letter that explains the decision.'
          : 'Choose a document to review.',
      )
      return
    }
    setBusy(true)
    try {
      const form = new FormData()
      form.set('kind', manual ? 'summary' : kind)
      if (bill && !manual) form.set('corrections', JSON.stringify(edits))
      if (manual) {
        Object.entries(totals).forEach(([key, value]) => form.set(key, value))
      } else {
        if (paste || bill) form.set('text', text)
        if (!paste) files.forEach((file) => form.append('file', file))
      }
      if (bill) {
        form.set('asked', asked)
        form.set('same_episode', String(confirmed))
      }
      const response = await fetch('/api/records/review', { method: 'POST', body: form })
      const data = await response.json()
      if (!response.ok)
        throw Error(
          typeof data.detail === 'string' ? data.detail : 'Please check the file format and try again.',
        )
      if (
        scan &&
        !manual &&
        data.balance?.status === 'incomplete' &&
        !data.notice_review &&
        !data.checks.length &&
        !data.issues.length &&
        !data.sources.length
      ) {
        setScanHelp(true)
        setManual(true)
        return
      }
      setResult(data)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="gc sp-review">
      <div className="gc-head">
        <div>
          <h1>{bill ? 'Does my bill add up?' : 'What does my insurer need?'}</h1>
          <p>
            {bill
              ? 'Check your balance after payments and see what to ask before leaving the hospital.'
              : 'Review a request or decision, check dates and prepare a reply.'}
          </p>
        </div>
        <button className="gc-link" onClick={() => go('home')}>
          <ArrowLeft size={16} />
          All tasks
        </button>
      </div>
      <div className="gc-columns">
        <div className="stack">
          {!result && (
            <form className="card" onSubmit={submit}>
              <fieldset className="stack" disabled={busy}>
                {bill && (
                  <div className="gc-mode">
                    <button
                      type="button"
                      aria-pressed={!manual}
                      onClick={() => {
                        clear()
                        setManual(false)
                      }}
                    >
                      Upload a bill
                    </button>
                    <button
                      type="button"
                      aria-pressed={manual}
                      onClick={() => {
                        clear()
                        setManual(true)
                      }}
                    >
                      Enter printed totals
                    </button>
                  </div>
                )}
                {manual && (
                  <>
                    {scanHelp && (
                      <div role="status" className="sp-flag">
                        <b>We couldn’t read the amounts clearly.</b>
                        <p>
                          Enlarge the scan on the right and copy the three amounts below, or choose
                          Upload a bill to try a clearer photo.
                        </p>
                      </div>
                    )}
                    <h2>Check the three printed figures</h2>
                    <p>
                      Use one INR bill summary. This checks only the numbers you type. Leave out
                      individual receipts and subtotals.
                    </p>
                    {(
                      [
                        ['bill_total', 'Bill total', 'The total above the receipt section.'],
                        [
                          'receipt_total',
                          'Total receipts',
                          'The total below all receipt rows. Include each payment only once.',
                        ],
                        [
                          'balance_shown',
                          'Outstanding amount',
                          'The balance printed at the bottom of the bill.',
                        ],
                      ] as const
                    ).map(([key, label, hint]) => (
                      <label key={key}>
                        {label}
                        <input
                          inputMode="decimal"
                          aria-label={label}
                          required
                          maxLength={40}
                          placeholder="₹ Amount in rupees"
                          value={totals[key]}
                          onChange={(e) => setTotals({ ...totals, [key]: e.target.value })}
                        />
                        <small>{hint}</small>
                      </label>
                    ))}
                  </>
                )}
                {bill && (
                  <label>
                    What is the hospital asking you to pay?
                    <input
                      inputMode="decimal"
                      placeholder="₹ Amount in rupees"
                      value={asked}
                      maxLength={40}
                      onChange={(e) => setAsked(e.target.value)}
                    />
                    <small>
                      {manual
                        ? 'Optional. Enter a separate amount only if you want to compare it.'
                        : 'Don’t know yet? Leave this blank. We’ll look for a balance on the bill.'}
                    </small>
                  </label>
                )}
                {!manual && (
                  <>
                    <h2>{bill ? 'Add your itemised bill' : 'Add your insurer message'}</h2>
                    {bill && (
                      <p>
                        Upload a final INR bill or bill summary. Include the bottom of the page with the
                        receipts and outstanding amount. Add separate receipts only if they are missing
                        from this bill.
                      </p>
                    )}
                    {!bill && (
                      <div className="gc-mode">
                        {['Upload letter', 'Paste text'].map((t, i) => (
                          <button
                            type="button"
                            key={t}
                            aria-pressed={paste === !!i}
                            onClick={() => {
                              clear()
                              setPaste(!!i)
                            }}
                          >
                            {t}
                          </button>
                        ))}
                      </div>
                    )}
                    {paste ? (
                      <label>
                        Decision and reason
                        <textarea
                          rows={7}
                          maxLength={12000}
                          placeholder="Paste the reason as written in the letter. Remove personal identifiers."
                          value={text}
                          onChange={(e) => {
                            clear()
                            setText(e.target.value)
                          }}
                        />
                      </label>
                    ) : (
                      <div
                        className="gc-drop"
                        onDragOver={(e) => e.preventDefault()}
                        onDrop={(e) => {
                          e.preventDefault()
                          if (!busy)
                            choose([...(bill ? files : []), ...Array.from(e.dataTransfer.files)])
                        }}
                      >
                        <input
                          ref={picker}
                          aria-label="Document for review"
                          type="file"
                          hidden
                          accept=".png,.jpg,.jpeg,.pdf"
                          multiple={bill}
                          onChange={(e) => {
                            if (e.target.files?.length)
                              choose([...(bill ? files : []), ...Array.from(e.target.files)])
                          }}
                        />
                        <button
                          type="button"
                          disabled={bill && files.length === 3}
                          onClick={() => picker.current?.click()}
                        >
                          <UploadCloud size={24} />
                          {files.length
                            ? bill
                              ? files.length === 3
                                ? '3 files added'
                                : 'Add a supporting file'
                              : 'Replace file'
                            : 'Drop a file here or browse'}
                        </button>
                        <small>PDF, JPG or PNG · 5 MB each · 6 pages total</small>
                        {files.map((file, i) => (
                          <div className="row" key={i}>
                            <FileText size={18} />
                            {i + 1}. {file.name}
                            <button
                              type="button"
                              onClick={() => choose(files.filter((_, j) => j !== i))}
                              aria-label={'Remove file ' + (i + 1)}
                            >
                              <X size={18} />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                    {bill && files.length > 1 && (
                      <label className="sp-confirm">
                        <input
                          type="checkbox"
                          required
                          checked={confirmed}
                          onChange={(e) => setConfirmed(e.target.checked)}
                        />
                        These files belong to the same patient and hospital visit.
                      </label>
                    )}
                    {bill && (
                      <label>
                        Insurer message (optional)
                        <textarea
                          rows={2}
                          maxLength={12000}
                          value={text}
                          placeholder="Paste a document request or decision here for help replying."
                          onChange={(e) => setText(e.target.value)}
                        />
                        <small>
                          Messages help prepare a reply. Use the hospital statement to verify payments.
                        </small>
                      </label>
                    )}
                  </>
                )}
                {error && (
                  <div className="alert" role="alert">
                    {error}
                  </div>
                )}
                <button type="submit" className="primary">
                  {busy
                    ? 'Checking locally…'
                    : manual
                      ? 'Compare totals'
                      : bill
                        ? 'Check my bill'
                        : 'Review my letter'}
                  <ArrowRight size={16} />
                </button>
              </fieldset>
            </form>
          )}
          {result && (
            <div tabIndex={-1} className="stack sp-answer" ref={answer}>
              <div className="row">
                <button className="outline" onClick={clear}>
                  Edit documents
                </button>
                <button
                  className="outline"
                  onClick={() => {
                    choose([])
                    setAsked('')
                    setText('')
                    setPaste(false)
                  }}
                >
                  Start over
                </button>
                <button className="outline" onClick={() => window.print()}>
                  <Printer size={16} />
                  Print or save PDF
                </button>
              </div>
              {'balance' in result ? (
                <>
                  {scan && !manual && (result.held || result.balance.status === 'incomplete') && (
                    <button
                      className="outline"
                      onClick={() => {
                        clear()
                        setManual(true)
                      }}
                    >
                      Check printed totals separately
                    </button>
                  )}
                  {result.review_fields && Object.keys(result.review_fields).length > 0 && (
                    <details className="card stack" open={result.held}>
                      <summary>Check or correct extracted amounts</summary>
                      <form className="stack" onSubmit={submit}>
                        {Object.entries(result.review_fields).map(([key, f]) => (
                          <label key={key}>
                            {labels[key]} · {f.status}
                            <small>
                              File {f.document}, page {f.page} · {f.method} · {f.quote}
                            </small>
                            <input
                              aria-label={'Correct ' + labels[key]}
                              maxLength={40}
                              required
                              value={edits[key] ?? f.value}
                              onChange={(e) => setEdits({ ...edits, [key]: e.target.value })}
                            />
                            {f.status === 'Needs review' && (
                              <small>
                                Check the digits against the original. The scan or amount needs
                                confirmation.
                              </small>
                            )}
                          </label>
                        ))}
                        <button className="primary" disabled={busy}>
                          Confirm changes and check again
                        </button>
                      </form>
                    </details>
                  )}
                  {Object.entries(edits).some(([k, v]) => result.review_fields?.[k]?.value !== v) ? (
                    <p role="status">Recheck your changes to see the updated balance.</p>
                  ) : (
                    <BillResult report={result} />
                  )}
                  {result.notice_review && (
                    <section className="stack" ref={letter} tabIndex={-1}>
                      {result.held && (
                        <p className="sp-flag">
                          Resolve the document issues above before preparing a reply.
                        </p>
                      )}
                      <LetterResult report={result.notice_review} go={go} pasted />
                    </section>
                  )}
                </>
              ) : (
                <LetterResult report={result} go={go} pasted={paste} />
              )}
            </div>
          )}
        </div>
        <aside className="stack">
          {scan && (manual || result || error) && <ScanPreview file={files[0]} />}
          {result && 'balance' in result ? (
            <>
              {result.notice_review && (
                <section className="card stack sp-insurer">
                  <h2>Insurer message</h2>
                  <p>
                    {
                      {
                        documents: 'Check which documents to provide.',
                        denial: 'Check the reason for the claim denial.',
                        cashless: 'Ask about reimbursement after a cashless refusal.',
                        unclear: 'Ask for written confirmation of your claim status.',
                      }[result.notice_review.notice]
                    }
                  </p>
                  {result.notice_review.deadlines.map((d, i) => (
                    <b key={i}>Timing mentioned · {d.date}</b>
                  ))}
                  <button
                    className="gc-link"
                    onClick={() => {
                      letter.current?.focus()
                      letter.current?.scrollIntoView({ block: 'start' })
                    }}
                  >
                    See message and next steps <ArrowRight size={16} />
                  </button>
                </section>
              )}
              {manual && (
                <section className="card stack">
                  <h2>Figures you entered</h2>
                  {result.sources.map((s) => (
                    <p key={s.field}>
                      {labels[s.field!]} · {s.quote}
                    </p>
                  ))}
                </section>
              )}
              {!manual && result.sources.length > 0 && (
                <section className="card stack sp-sources">
                  <h2>What we read</h2>
                  <small>
                    {result.figures.receipts !== undefined &&
                    result.sources.some((s) => s.method === 'OCR')
                      ? 'Check the digits against your scan. OCR can read commas as dots. The comparison uses rupees and requires the printed balance to match.'
                      : 'Check these lines against the original files.'}
                  </small>
                  {files.map((file, i) => (
                    <div key={i} className="stack">
                      <b>
                        <FileText size={15} /> {i + 1}. {file.name}
                      </b>
                      {result.sources
                        .filter((s) => s.document === i + 1)
                        .map((s, j) => (
                          <p key={j}>
                            {s.field && labels[s.field] && <strong>{labels[s.field]} · </strong>}Document{' '}
                            {s.document} · Page {s.page}
                            {s.method && ' · ' + s.method}
                            <span>{s.quote}</span>
                          </p>
                        ))}
                    </div>
                  ))}
                </section>
              )}
            </>
          ) : manual && scan ? null : (
            <section className="card stack gc-help">
              <div className="gc-icon">
                <ScanLine />
              </div>
              <h2>{bill ? 'What counts as a payment?' : 'Which part should I include?'}</h2>
              <p>
                {bill
                  ? 'Use the total in the receipts section, or the payments marked as received. An approval alone doesn’t tell us whether money reached the hospital.'
                  : 'Include the exact decision or request, the reason, any deadline and the policy clause mentioned.'}
              </p>
              <div className="gc-tip">
                <ShieldCheck />
                <div>
                  <b>{bill ? 'You don’t need insurance details' : 'You stay in control'}</b>
                  <p>
                    {bill
                      ? 'We check the arithmetic. For a row-by-row check, use a bill with columns for service, quantity, rate and amount in that order.'
                      : 'We look for stated reasons and suggest questions. You decide whether to use the draft or ask for more information.'}
                  </p>
                </div>
              </div>
            </section>
          )}
          <div className="gc-note">
            <LockKeyhole size={16} />
            Fictional records only. Processed on this device. Check scanned text against the original. No
            documents are sent to an AI provider.
          </div>
        </aside>
      </div>
    </section>
  )
}
