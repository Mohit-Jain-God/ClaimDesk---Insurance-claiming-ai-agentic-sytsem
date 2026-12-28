import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ArrowRight,
  CloudUpload,
  FileText,
  Users,
  ChevronRight,
  X,
  Hospital,
  Stethoscope,
  FlaskConical,
  Files,
  ShieldCheck,
  FileWarning,
  Paperclip,
  MessagesSquare,
} from 'lucide-react'
import { analyze, labels, type Report } from './api'
import { fresh, paise, submitCase, useDesk, type Snapshot, type Entry } from './caseApi'

const empty = { member_id: '', treatment: '', amount: '', schedule: '', service_date: '' }
const householdFiles = ['invoice.png', 'report.pdf', 'estimate.jpg']
const examples = [
  {
    name: 'Sen household',
    hint: 'Two people, three documents',
    Icon: Users,
    household: true,
    question:
      'My husband needs knee surgery costing 4.5 lakh and I have physiotherapy bills of 30 thousand. We have two corporate insurance policies. How much will we need to pay?',
  },
  {
    name: 'Missing schedule',
    hint: 'Resume after clarification',
    Icon: FileWarning,
    rows: [{ ...empty, member_id: 'M108', treatment: 'MRI', amount: '45000' }],
  },
  {
    name: 'Limited coverage',
    hint: 'A bill above plan limits',
    Icon: ShieldCheck,
    rows: [{ ...empty, member_id: 'M103', treatment: 'Hip replacement', amount: '900000' }],
  },
  {
    name: 'Hospital stay',
    hint: 'Known plan benefits',
    Icon: Hospital,
    id: 'hospital',
    question: 'How much will I pay out of pocket?',
  },
  {
    name: 'Day surgery',
    hint: 'Overlapping benefits',
    Icon: Stethoscope,
    id: 'surgery',
    question: 'How much does my secondary plan pay?',
  },
  {
    name: 'Diagnostic tests',
    hint: 'Amounts with paise',
    Icon: FlaskConical,
    id: 'diagnostics',
    question: 'How is the bill split between both plans and me?',
  },
  { name: 'Conflicting records', hint: 'MRI and surgery estimate', Icon: Files, clinical: true },
  {
    name: 'Single-policy comparison',
    hint: 'Try primary cover alone',
    Icon: ShieldCheck,
    single: true,
    rows: [{ ...empty, member_id: 'M104', treatment: 'MRI', amount: '96000' }],
  },
]
type Example = (typeof examples)[number]
export const uploadNames = new Map<string, string[]>()
export function EditionPicker({ value, onChange }: { value: string; onChange: (s: string) => void }) {
  const { editions } = useDesk()
  return (
    <label>
      Policy source
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Campus demo · mock benefits</option>
        {editions.map((p) => (
          <option key={p.id} value={p.id}>
            {p.insurer} · {p.product} · {p.version} · wording only
          </option>
        ))}
      </select>
    </label>
  )
}
export function Consent({
  value,
  change,
  follow = false,
}: {
  value: boolean
  change: (b: boolean) => void
  follow?: boolean
}) {
  const { enabled } = useDesk()
  return enabled ? (
    <label className="check">
      <input type="checkbox" checked={value} onChange={(e) => change(e.target.checked)} />
      Allow Gemini to{' '}
      {follow
        ? 'classify this follow-up using my question and two context flags'
        : 'plan using my synthetic question and attachment presence'}
      . Charges may apply.
    </label>
  ) : (
    <small>Local processing · Gemini is disabled</small>
  )
}
function Uploads({
  files,
  setFiles,
  fail,
}: {
  files: File[]
  setFiles: (f: File[]) => void
  fail: (e: string) => void
}) {
  const pick = useRef<HTMLInputElement>(null)
  const replace = useRef(-1)
  const [drag, setDrag] = useState(false)
  function add(list: FileList | null) {
    if (!list?.length) return
    const next = files.slice()
    if (replace.current >= 0) next.splice(replace.current, 1, ...list)
    else next.push(...list)
    replace.current = -1
    if (
      next.length > 3 ||
      next.some(
        (f) =>
          !f.size ||
          f.size > 5242880 ||
          !['application/pdf', 'image/png', 'image/jpeg'].includes(f.type),
      )
    )
      return fail('Choose up to three non-empty PDF, PNG or JPEG files of 5 MB each.')
    setFiles(next)
  }
  return (
    <>
      <input
        ref={pick}
        hidden
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        multiple
        onChange={(e) => {
          add(e.target.files)
          e.target.value = ''
        }}
      />
      <button
        type="button"
        className={'drop ' + (drag ? 'drag' : '')}
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDrag(false)
          replace.current = -1
          add(e.dataTransfer.files)
        }}
        onClick={() => {
          replace.current = -1
          pick.current?.click()
        }}
      >
        <CloudUpload size={29} />
        <span>
          Drop documents here or <b>browse files</b>
        </span>
        <small>PDF, JPG or PNG · Up to 3 files, 5 MB each</small>
        <small>For a household, label each bill with a member ID. Use one bill per member.</small>
      </button>
      {files.map((f, i) => (
        <div className="selected" key={i}>
          <FileText size={18} />
          <div>{f.name}</div>
          <button
            type="button"
            onClick={() => {
              const link = URL.createObjectURL(f)
              window.open(link, '_blank', 'noopener')
              setTimeout(() => URL.revokeObjectURL(link), 60000)
            }}
          >
            Preview
          </button>
          <button
            type="button"
            onClick={() => {
              replace.current = i
              pick.current?.click()
            }}
          >
            Replace
          </button>
          <button
            type="button"
            aria-label={'Remove ' + f.name}
            onClick={() => setFiles(files.filter((_, j) => i !== j))}
          >
            <X size={17} />
          </button>
        </div>
      ))}
    </>
  )
}

export function Home({
  mode,
  complete,
  showHelp,
  view,
  onResume,
}: {
  mode: string
  complete?: (r: Report) => void
  showHelp?: () => void
  view?: Snapshot
  onResume?: () => void
}) {
  const { go } = useDesk()
  const [sample, setSample] = useState<Example>()
  const [files, setFiles] = useState<File[]>([])
  const [error, setError] = useState('')
  const [live, setLive] = useState(false)
  const [question, setQuestion] = useState(
    view?.request.question || (mode === 'coordination' ? fresh : ''),
  )
  const [edition, setEdition] = useState(view?.request.edition || '')
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(0)
  const [rows, setRows] = useState<(typeof empty & Pick<Entry, 'bill'>)[]>(
    view?.request.entries.map((r) => ({
      ...r,
      amount: r.bill ? String(r.bill.gross / 100) : '',
      service_date: r.service_date || '',
    })) || [empty],
  )
  const controller = useRef(new AbortController())
  const manual = useRef<HTMLDetailsElement>(null)
  const form = useRef<HTMLFormElement>(null)
  const assistant = mode === 'assistant',
    home = mode === 'home'
  const [expanded, setExpanded] = useState(!home && !assistant)
  const [attach, setAttach] = useState(!assistant)
  const [quick, setQuick] = useState(false)
  const waiting = view?.status.startsWith('WAITING')
  useEffect(() => () => controller.current.abort(), [])
  function choose(x?: Example) {
    setSample(x)
    setFiles([])
    setRows(x?.rows || [empty])
    setError('')
    setLive(false)
    setQuestion(x?.question || (x ? fresh : ''))
    setExpanded(!!x?.rows || (!!x?.household && !home))
    setEdition('')
    setQuick(!!x?.id)
    if (manual.current) manual.current.open = false
    form.current?.scrollIntoView({ block: 'nearest' })
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    setError('')
    setBusy(true)
    const data = new FormData(e.currentTarget)
    const statement = sample?.id || quick || Object.keys(labels).some((k) => data.get(k))
    const signal = controller.current.signal
    try {
      if (statement && complete) {
        if (!question.trim()) throw Error('Enter a question about the bill.')
        const result = await analyze(data, files, sample?.id)
        if (!signal.aborted)
          complete({
            result,
            question,
            source: sample
              ? 'Sample · ' + sample.name
              : files.length
                ? 'Uploaded documents'
                : 'Manual entry',
            names: sample ? [sample.name + '.pdf'] : files.map((f) => f.name),
          })
        return
      }
      if (!question.trim() && !files.length && home && !expanded) {
        go('coordination')
        return
      }
      const body = new FormData()
      const entries: Entry[] = rows.map((row) => {
        const { member_id, treatment, service_date, schedule, amount } = row
        const original = row.bill
        if (
          original &&
          Object.entries(original).some(([k, v]) => k !== 'gross' && v) &&
          (!amount ||
            !view?.request.entries.some(
              (entry) => entry.bill === original && entry.member_id === member_id.toUpperCase(),
            ))
        ) {
          throw Error(
            'Keep the original member and bill for existing deductions or advances. Start a new analysis to replace them.',
          )
        }
        return {
          member_id: member_id.toUpperCase(),
          treatment,
          service_date: service_date || null,
          schedule,
          bill: amount ? { ...original, gross: paise(amount) } : null,
        }
      })
      body.set(
        'request',
        JSON.stringify({
          entries,
          question: question.trim() || fresh,
          edition,
          conversation: true,
          sample: !!sample || !!view?.request.sample,
          mode: live ? 'live' : 'local',
          consent: live,
        }),
      )
      if (view) {
        body.set('revision', String(view.revision))
        body.set('edit', 'true')
      }
      for (const f of files) body.append('documents', f)
      const paths = sample?.clinical
        ? ['clinical/scan.pdf', 'clinical/estimate.pdf']
        : sample?.household
          ? householdFiles.map((name) => 'household/' + name)
          : []
      for (const path of paths) {
        const response = await fetch('/samples/' + path, { signal })
        if (!response.ok) throw Error('Sample unavailable. Check the local server.')
        body.append('documents', await response.blob(), path.split('/')[1])
      }
      const id = view?.case_id || crypto.randomUUID()
      setLive(false)
      await submitCase(body, id, setProgress, signal)
      if (signal.aborted) return
      if (files.length)
        uploadNames.set(
          id,
          files.map((f) => f.name),
        )
      if (onResume) onResume()
      else go('case/' + id + (assistant ? '/chat' : sample?.single ? '/single' : ''))
    } catch (e) {
      const message = (e as Error).message
      if (message.includes('missing amounts') && manual.current) manual.current.open = true
      setError(message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      {!view && (
        <section className="welcome">
          <div>
            <h1>
              {home
                ? 'Know your share of the bill.'
                : assistant
                  ? 'Ask an insurance question'
                  : 'New analysis'}
            </h1>
            <p>
              {home
                ? 'Choose your health plan, check a treatment and see how much you may need to pay.'
                : assistant
                  ? 'Start a conversation or continue one from My Analyses.'
                  : 'Add your fictional records or enter member details for a local estimate.'}
            </p>
            {home && (
              <a className="primary gc-start" href="http://127.0.0.1:8000/#check">
                Choose my plans &amp; check coverage <ArrowRight size={18} />
              </a>
            )}
          </div>
          {home && <img src="/illustration.svg" alt="" />}
        </section>
      )}
      {!view && home && (
        <div className="gc-legacy-header">
          <h2>Practice area</h2>
          <p>
            Use fictional records below to explore household cases. For your own plan, start with the
            coverage check above.
          </p>
        </div>
      )}
      <div className={!view && !assistant ? 'layout desk-start' : ''}>
        <form
          ref={form}
          className="card start"
          aria-busy={busy}
          onSubmit={submit}
          onChange={(e) => {
            if (!(e.target instanceof HTMLInputElement && e.target.type === 'checkbox')) setLive(false)
          }}
        >
          <fieldset disabled={busy} className="stack">
            <div className="row">
              <h2>
                {view
                  ? waiting
                    ? 'Confirm the missing details'
                    : 'Edit details'
                  : assistant
                    ? 'AI Assistant'
                    : home
                      ? 'New analysis'
                      : 'Case details'}
              </h2>
              <small className="fiction">Fictional data only</small>
            </div>
            {sample && (
              <div className="row selection">
                <b>Sample · {sample.name}</b>
                <button className="link" type="button" onClick={() => choose()}>
                  Use my files
                </button>
              </div>
            )}
            {assistant && (
              <div className="inline">
                {['What is a deductible?', 'Who pays first?', 'What documents are missing?'].map((q) => (
                  <button key={q} type="button" className="chip" onClick={() => setQuestion(q)}>
                    {q}
                  </button>
                ))}
              </div>
            )}
            {sample?.clinical && (
              <p>
                Run the analysis to compare two fictional records. Review the conflict before replacing
                both documents.
              </p>
            )}
            {sample?.household && (
              <div className="stack">
                <p>
                  Run the analysis to match these fictional records by member ID and calculate both
                  plans.
                </p>
                <div className="row">
                  {householdFiles.map((name) => (
                    <a key={name} href={'/samples/household/' + name} download>
                      {name}
                    </a>
                  ))}
                </div>
              </div>
            )}
            {!sample?.household && !sample?.id && !sample?.clinical && attach && (
              <div>
                {view && !!view.records?.length && (
                  <p>
                    Leave blank to reuse the current files. To correct a record, upload the complete
                    replacement set.
                  </p>
                )}
                <Uploads
                  files={files}
                  setFiles={(f) => {
                    setFiles(f)
                    setLive(false)
                    setError('')
                  }}
                  fail={setError}
                />
              </div>
            )}
            <label>
              {view ? 'Question' : 'Your question'}
              <textarea
                name="question"
                rows={2}
                value={question}
                maxLength={500}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="How much will I need to pay?"
              />
            </label>
            {assistant && !attach && (
              <button className="link" type="button" onClick={() => setAttach(true)}>
                <Paperclip size={16} />
                Attach documents
              </button>
            )}
            {!sample?.id && (
              <>
                <div className="row">
                  <button
                    className="link"
                    type="button"
                    aria-expanded={expanded}
                    onClick={() => {
                      setQuick(false)
                      setLive(false)
                      setExpanded(!expanded)
                    }}
                  >
                    {expanded ? 'Hide details' : 'Add member or policy details'}
                  </button>
                  {home && (
                    <button className="link" type="button" onClick={showHelp}>
                      File format
                    </button>
                  )}
                </div>
                {expanded && (
                  <div className="stack">
                    {view?.records?.length ? (
                      <small>
                        From records ·{' '}
                        {view.records
                          .flatMap((r) =>
                            r.fields
                              .filter((f) =>
                                ['member', 'procedure', 'net', 'estimate', 'gross'].includes(f.field),
                              )
                              .map((f) => f.value),
                          )
                          .join(' · ') || 'See Documents and evidence'}
                      </small>
                    ) : null}
                    <EditionPicker value={edition} onChange={setEdition} />
                    {!edition && (
                      <>
                        {rows.map((r, i) => (
                          <section key={i} className="member stack">
                            <div className="row">
                              <b>Member {i + 1}</b>
                              {rows.length > 1 && (
                                <button
                                  className="link"
                                  type="button"
                                  onClick={() => setRows(rows.filter((_, j) => j !== i))}
                                >
                                  Remove
                                </button>
                              )}
                            </div>
                            {r.bill && Object.entries(r.bill).some(([k, v]) => k !== 'gross' && v) && (
                              <small>
                                Existing deductions and advances will carry over to the revised bill.
                              </small>
                            )}
                            <div className="pair">
                              {(
                                ['member_id', 'treatment', 'amount', 'service_date', 'schedule'] as const
                              ).map((field, j) => (
                                <label key={field}>
                                  {
                                    [
                                      'Member ID',
                                      'Treatment',
                                      'Bill total (₹)',
                                      'Service date',
                                      'Schedule reference',
                                    ][j]
                                  }
                                  <input
                                    type={j === 3 ? 'date' : 'text'}
                                    inputMode={j === 2 ? 'decimal' : undefined}
                                    placeholder={
                                      ['e.g. M103', 'e.g. MRI', 'From invoice', '', 'Only if requested'][
                                        j
                                      ]
                                    }
                                    value={r[field]}
                                    onChange={(e) =>
                                      setRows(
                                        rows.map((row, k) =>
                                          i === k ? { ...row, [field]: e.target.value } : row,
                                        ),
                                      )
                                    }
                                  />
                                </label>
                              ))}
                            </div>
                          </section>
                        ))}
                        <small>
                          Leave fields blank to read them from a record. The default service date is 1
                          June 2026. Demo schedule for M108 is S108.
                        </small>
                        {rows.length < 6 && (
                          <button
                            type="button"
                            className="link"
                            onClick={() => setRows([...rows, empty])}
                          >
                            + Add member
                          </button>
                        )}
                      </>
                    )}
                    <Consent value={live} change={setLive} />
                  </div>
                )}
                {home && !sample && !expanded && (
                  <details ref={manual} onToggle={(e) => setQuick(e.currentTarget.open)}>
                    <summary>
                      <ChevronRight size={16} />
                      Enter amounts manually
                    </summary>
                    <small>Quick estimate with supplied benefits · temporary</small>
                    <div className="amounts">
                      {Object.entries(labels).map(([key, title]) => (
                        <label key={key}>
                          {title}
                          <input name={key} inputMode="decimal" />
                        </label>
                      ))}
                    </div>
                  </details>
                )}
              </>
            )}
            {error && (
              <div role="alert" className="alert">
                {error}
              </div>
            )}
            {busy && <progress aria-label="Upload progress" value={progress} max={100} />}
            <button className="primary">
              {busy
                ? 'Analyzing…'
                : waiting
                  ? 'Resume analysis'
                  : view
                    ? 'Recheck analysis'
                    : home
                      ? 'Start new analysis'
                      : assistant
                        ? 'Ask assistant'
                        : 'Run analysis'}
              <ArrowRight size={18} />
            </button>
          </fieldset>
        </form>
        {!view && !assistant && (
          <div className="stack">
            <section className="card examples">
              <h2>Explore sample cases</h2>
              {(home ? examples.slice(0, 6) : [...examples.slice(0, 3), ...examples.slice(6)]).map(
                (x, i) => (
                  <button
                    className="example"
                    key={x.name}
                    disabled={busy}
                    aria-pressed={sample?.name === x.name}
                    onClick={() => choose(x)}
                  >
                    <span className={'tile ' + ['hospital', 'surgery', 'diagnostics'][i % 3]}>
                      <x.Icon size={20} />
                    </span>
                    <span>
                      <b>{!home && i < 2 ? ['Try household', 'Try missing schedule'][i] : x.name}</b>
                      <small>{x.hint}</small>
                    </span>
                    <ChevronRight size={16} />
                  </button>
                ),
              )}
            </section>
            {view === undefined && sample === undefined && !home && (
              <small>
                For the conflict exercise, download the{' '}
                <a href="/samples/clinical/corrected.pdf" download>
                  corrected MRI
                </a>{' '}
                and{' '}
                <a href="/samples/clinical/estimate.pdf" download>
                  estimate
                </a>{' '}
                before starting.
              </small>
            )}
            {home && (
              <div className="shortcuts">
                <button onClick={() => go('coordination')}>
                  <MessagesSquare size={17} />
                  Coordinate two plans
                </button>
                <button onClick={() => go('tools')}>
                  <Files size={17} />
                  Open document &amp; policy workspace
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  )
}
