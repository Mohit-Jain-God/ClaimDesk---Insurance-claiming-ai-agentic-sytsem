import { useState } from 'react'
import { Assistance, Settlement, post, useEditions } from './Assistance'
import { DocumentHelp, type Go } from './Support'
import { Outcome, sampleFiles, type Result } from './Guided'
const scenarios = [
  ['Emergency admission', 'Find the first questions to ask the hospital, even without documents.'],
  [
    'Two insurance policies',
    'Read an estimate and report, compare the plans and inspect the calculation.',
  ],
  [
    'A balance that looks wrong',
    'Enter the insurer credit and deposit. Compare the amount the hospital requested.',
  ],
  ['Cashless declined', 'Check the reason in a fictional letter and edit a request for clarification.'],
  ['Officer review', 'Ask about a waiting period and review a draft against public wording.'],
  ['Conflicting reports', 'Find a mismatch between two records, replace the report and retry.'],
]
function PracticeCase({ conflict }: { conflict: boolean }) {
  const [wrong, change] = useState(conflict)
  const [question, set] = useState('What will I pay for knee surgery?')
  const [count, plan] = useState('both')
  const [busy, wait] = useState(false)
  const [error, warn] = useState('')
  const [result, show] = useState<Result>()
  const [date, when] = useState('2026-05-19')
  const [custom, manual] = useState(false)
  const [amount, cost] = useState('164325.20')
  if (result)
    return (
      <div className="gc">
        <Outcome data={result} start={() => show(undefined)} edit={() => show(undefined)} />
      </div>
    )
  return (
    <form
      className="card stack"
      onSubmit={async (e) => {
        e.preventDefault()
        wait(true)
        warn('')
        try {
          const form = new FormData()
          const plans = [
            { key: 'cedar', role: 'employee' },
            { key: 'harbour', role: 'dependent' },
          ].filter((p) => count === 'both' || count === p.key)
          if (plans.length === 1) plans[0].role = 'employee'
          form.set(
            'request',
            JSON.stringify({ mode: 'simulation', plans, question, date, ...(custom ? { amount } : {}) }),
          )
          if (!custom) {
            const files = await sampleFiles()
            if (wrong) {
              const report = await fetch('/api/records/simulation/example/conflict')
              if (!report.ok) throw Error('Practice document unavailable.')
              files[1] = new File([await report.blob()], 'Supporting report.pdf', {
                type: 'application/pdf',
              })
            }
            files.forEach((file) => form.append('files', file))
          }
          const r = await fetch('/api/records/check', { method: 'POST', body: form })
          const value = await r.json()
          if (!r.ok)
            throw Error(
              typeof value.detail === 'string' ? value.detail : 'Check the treatment and amount.',
            )
          show(value)
        } catch (e) {
          warn((e as Error).message)
        } finally {
          wait(false)
        }
      }}
    >
      <fieldset className="stack" disabled={busy} onChange={() => warn('')}>
        <h2>{conflict ? 'Compare the two sources' : 'Plan a treatment with two policies'}</h2>
        <label>
          Question
          <input required maxLength={500} value={question} onChange={(e) => set(e.target.value)} />
        </label>
        <label>
          Planned date
          <input type="date" required value={date} onChange={(e) => when(e.target.value)} />
        </label>
        <label>
          Simulated policies
          <select value={count} onChange={(e) => plan(e.target.value)}>
            <option value="both">Cedar Health first and Harbour Care second</option>
            <option value="cedar">Cedar Health only</option>
            <option value="harbour">Harbour Care only</option>
          </select>
        </label>
        {!conflict && (
          <label className="as-check">
            <input type="checkbox" checked={custom} onChange={(e) => manual(e.target.checked)} />
            Replace both documents with my own fictional question and amount
          </label>
        )}
        {custom ? (
          <label>
            Estimated cost (₹)
            <input required value={amount} onChange={(e) => cost(e.target.value)} />
          </label>
        ) : (
          <div className="as-flex">
            <a target="_blank" rel="noreferrer" href="/api/records/simulation/example/estimate">
              Read estimate ↗
            </a>
            <a
              target="_blank"
              rel="noreferrer"
              href={'/api/records/simulation/example/' + (wrong ? 'conflict' : 'report')}
            >
              Read clinical report ↗
            </a>
          </div>
        )}
        {error && (
          <div className="alert" role="alert">
            {error}
          </div>
        )}
        {conflict && (
          <button
            type="button"
            className="outline"
            onClick={() => {
              change(!wrong)
              warn('')
            }}
          >
            {wrong ? 'Replace with corrected report' : 'Restore mismatched report'}
          </button>
        )}
        <button className="primary">{busy ? 'Checking the records…' : 'Check this case'}</button>
      </fieldset>
    </form>
  )
}
type Review = {
  draft: string
  tasks: string[]
  findings: { title: string; message: string; sources: { page: number; quote: string }[] }[]
}
function PracticeOfficer() {
  const list = useEditions().filter((p) => p.profile === 'verified_public' || !p.profile)
  const [key, select] = useState('')
  const [treatment, name] = useState('Hip replacement')
  const [question, ask] = useState('Does a waiting period or exclusion apply to hip replacement?')
  const [data, show] = useState<Review>()
  const [busy, wait] = useState(false)
  const [error, warn] = useState('')
  const [reply, edit] = useState('')
  const [reviewed, check] = useState(false)
  const [posted, send] = useState(false)
  function reset() {
    show(undefined)
    warn('')
    check(false)
    send(false)
  }
  return (
    <div className="as-grid">
      <form
        className="card stack"
        onSubmit={async (e) => {
          e.preventDefault()
          reset()
          wait(true)
          try {
            const r = await post<Review>('simulation/review', { edition: key, treatment, question })
            show(r)
            edit(r.draft)
          } catch (e) {
            warn((e as Error).message)
          } finally {
            wait(false)
          }
        }}
      >
        <fieldset disabled={busy} className="stack" onChange={reset}>
          <h2>Employee question</h2>
          <label>
            Public policy
            <select required value={key} onChange={(e) => select(e.target.value)}>
              <option value="">Choose an edition</option>
              {list.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.product} · {p.version}
                </option>
              ))}
            </select>
          </label>
          <label>
            Treatment
            <input required value={treatment} onChange={(e) => name(e.target.value)} />
          </label>
          <label>
            Question
            <textarea rows={3} value={question} onChange={(e) => ask(e.target.value)} required />
          </label>
          <button className="primary">{busy ? 'Checking policy…' : 'Request practice review'}</button>
        </fieldset>
        {error && <p role="alert">{error}</p>}
        {posted && (
          <div className="as-message">
            <h3>Officer response</h3>
            <p>{reply}</p>
          </div>
        )}
      </form>
      <div className="card stack">
        <h2>Officer desk</h2>
        <p>
          Practice only. This reply stays in this tab. No employee records or review queue are accessed.
        </p>
        {data && (
          <>
            <strong>{data.tasks[0]}</strong>
            {data.findings.map((f, i) => (
              <details key={i}>
                <summary>{f.title}</summary>
                <p>{f.message}</p>
                {f.sources.map((s, j) => (
                  <p key={j}>
                    Page {s.page} · {s.quote}
                  </p>
                ))}
              </details>
            ))}
            <label>
              Review draft
              <textarea
                rows={8}
                disabled={posted}
                value={reply}
                maxLength={1200}
                onChange={(e) => {
                  edit(e.target.value)
                  check(false)
                }}
              />
            </label>
            <label className="as-check">
              <input
                type="checkbox"
                checked={reviewed}
                disabled={posted}
                onChange={(e) => check(e.target.checked)}
              />
              I checked the evidence and reviewed this reply.
            </label>
            <button
              className="primary"
              disabled={!reviewed || posted || !reply.trim()}
              onClick={() => send(true)}
            >
              {posted ? 'Shared in this exercise' : 'Show reply to employee'}
            </button>
          </>
        )}
      </div>
    </div>
  )
}
export function ProductDemo({ go }: { go: Go }) {
  const [n, pick] = useState(-1)
  return (
    <section className="as-page stack">
      <div className="row">
        <h1>Explore demo</h1>
        <button className="outline" onClick={() => (n < 0 ? go('home') : pick(-1))}>
          {n < 0 ? 'Back home' : 'All scenarios'}
        </button>
      </div>
      <p>Fictional examples · Change the inputs and run each check locally. No claims are submitted.</p>
      {n < 0 ? (
        <div className="as-grid">
          {scenarios.map(([title, info], i) => (
            <button className="card as-demo-choice" key={title} onClick={() => pick(i)}>
              <strong>{title}</strong>
              <small>{info}</small>
            </button>
          ))}
        </div>
      ) : n === 0 ? (
        <Assistance
          go={go}
          mode="hospital"
          initial="My father has been admitted in an emergency. I have company insurance. What should I do?"
        />
      ) : n === 2 ? (
        <Settlement go={go} example />
      ) : n === 3 ? (
        <DocumentHelp
          go={go}
          kind="rejection"
          example={
            'Cashless request has been rejected.\nReason for rejection: Missing admission note. Please provide the discharge summary.'
          }
        />
      ) : n === 4 ? (
        <PracticeOfficer />
      ) : (
        <PracticeCase conflict={n === 5} />
      )}
    </section>
  )
}
