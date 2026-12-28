import { useState, useRef, useEffect } from 'react'
import { SendHorizontal, Copy, Paperclip, ArrowLeft, ChevronRight } from 'lucide-react'
import { api, post, url, useDesk, format, money, type Snapshot, type Send } from './caseApi'
import { analyze, labels, type Report } from './api'
import { Home, Consent, EditionPicker, uploadNames } from './Home'
import { Activity, Policy, Evidence, Citations } from './Evidence'
import { Metrics, Compare, Financial } from './Financial'
import { Outputs } from './Outputs'

const tabs: Record<string, string> = {
  overview: 'Overview',
  chat: 'Assistant',
  financial: 'Financial breakdown',
  evidence: 'Documents and evidence',
  policy: 'Policy references',
  activity: 'Agent activity',
  outputs: 'Generated outputs',
  compare: 'Compare scenarios',
  edit: 'Edit details',
  history: 'My Analyses',
}
function Conversation({
  v,
  busy,
  send,
  select,
}: {
  v: Snapshot
  busy: boolean
  send: Send
  select: (s: string) => void
}) {
  const [text, setText] = useState('')
  const [member, setMember] = useState('')
  const [edition, setEdition] = useState(v.request.edition)
  const [live, setLive] = useState(false)
  const [copied, setCopied] = useState('')
  const end = useRef<HTMLDivElement>(null)
  const [last, setLast] = useState(v.messages.length)
  useEffect(() => {
    if (v.messages.length > last) {
      setLast(v.messages.length)
      end.current?.scrollIntoView({ block: 'center' })
    }
  }, [v.messages.length])
  const waiting = v.status.startsWith('WAITING')
  return (
    <section className="card chat stack">
      <h2>Case conversation</h2>
      {v.messages.map((m, i) => (
        <article className="stack" key={i}>
          <p className="userText">{m.question}</p>
          <div className="stack answerBox">
            <small>
              ClaimDesk · {m.mode === 'live' ? 'Gemini routing' : 'Local'} · Revision {m.revision}
            </small>
            <p>{m.answer}</p>
            {m.totals && <Metrics t={m.totals} />}
            <Citations clauses={m.clauses} />
            <div className="inline">
              {m.link && (
                <button disabled={busy} className="link" onClick={() => select(m.link!)}>
                  {tabs[m.link]}
                  <ChevronRight size={15} />
                </button>
              )}
              <button
                className="link"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(m.answer)
                    setCopied('Copied response ' + (i + 1))
                  } catch {
                    setCopied('Select the response to copy it manually.')
                  }
                }}
              >
                <Copy size={15} />
                Copy response
              </button>
            </div>
          </div>
        </article>
      ))}
      <div ref={end} role="status">
        {busy ? 'Checking the case…' : copied}
      </div>
      <div className="inline">
        {(v.totals
          ? [
              'Why do I pay this amount?',
              'What if I have only one policy?',
              'What is my remaining deductible?',
            ]
          : ['What document should I upload next?', 'What is a deductible?']
        ).map((q) => (
          <button className="chip" key={q} onClick={() => setText(q)}>
            {q}
          </button>
        ))}
      </div>
      <form
        onSubmit={async (e) => {
          e.preventDefault()
          if (!text.trim() || busy) return
          setLive(false)
          if (await send(text, { member, edition, live, consent: live })) setText('')
        }}
      >
        <fieldset disabled={busy} className="stack">
          <div className="pair">
            {v.sources?.length > 1 && (
              <label>
                Patient
                <select value={member} onChange={(e) => setMember(e.target.value)}>
                  <option value="">Household</option>
                  {v.sources.map(
                    ([p], i) =>
                      p && (
                        <option key={i} value={p.terms.member_id}>
                          {p.patient}
                        </option>
                      ),
                  )}
                </select>
              </label>
            )}
            <EditionPicker
              value={edition}
              onChange={(s) => {
                setEdition(s)
                setLive(false)
              }}
            />
          </div>
          <label>
            Follow-up question
            <textarea
              value={text}
              required
              maxLength={500}
              onChange={(e) => {
                setText(e.target.value)
                setLive(false)
              }}
              placeholder={
                waiting ? 'Provide a member ID, treatment or schedule…' : 'Ask about this analysis…'
              }
            />
          </label>
          <Consent follow value={live} change={setLive} />
          <div className="row">
            {v.revision < 3 && (
              <button type="button" className="link" onClick={() => select('edit')}>
                <Paperclip size={16} />
                Attach or correct documents
              </button>
            )}
            <button className="primary">
              Send message
              <SendHorizontal size={17} />
            </button>
          </div>
        </fieldset>
      </form>
    </section>
  )
}

function Statement({ v, complete }: { v: Snapshot; complete: (r: Report) => void }) {
  const [busy, setBusy] = useState(false)
  const facts = v.records!.flatMap((r) => r.fields.map((f) => f.field))
  const missing = Object.entries(labels).filter(([key]) => !facts.includes(key))
  const form = useRef<HTMLFormElement>(null)
  useEffect(() => {
    if (!missing.length) form.current?.requestSubmit()
  }, [])
  const [error, setError] = useState(
    missing.length ? 'Enter missing amounts in INR — ' + missing.map((x) => x[1]).join(', ') : '',
  )
  return (
    <form
      ref={form}
      className="card stack"
      onSubmit={async (e) => {
        e.preventDefault()
        if (busy) return
        const data = new FormData(e.currentTarget)
        data.set('question', v.request.question)
        setBusy(true)
        try {
          const names = uploadNames.get(v.case_id) || v.records!.map((_, i) => 'Document ' + (i + 1))
          const files = await Promise.all(
            names.map(async (name, i) => {
              const res = await fetch(url(v.case_id) + '/source/' + (i + 1) + '?revision=' + v.revision)
              if (!res.ok) throw Error('Check the source document.')
              const blob = await res.blob()
              return new File([blob], name, { type: blob.type })
            }),
          )
          const result = await analyze(data, files)
          if (document.querySelector('#statement-' + v.case_id))
            complete({ result, question: v.request.question, source: 'Uploaded documents', names })
        } catch (e) {
          setError((e as Error).message)
        } finally {
          setBusy(false)
        }
      }}
      id={'statement-' + v.case_id}
    >
      <h2>Quick estimate · supplied benefits</h2>
      <p>This statement has an eligible amount. Complete a temporary assessment with known benefits.</p>
      {error && (
        <div role="alert" className="alert">
          {error}
        </div>
      )}
      {missing.map(([key, name]) => (
        <label key={key}>
          {name}
          <input name={key} inputMode="decimal" required />
        </label>
      ))}
      <button className="primary" disabled={busy}>
        Start new analysis
      </button>
    </form>
  )
}

export function Coordination({
  id,
  section,
  complete,
}: {
  id: string
  section?: string
  complete: (r: Report) => void
}) {
  const { go } = useDesk()
  const [data, setData] = useState<Snapshot>()
  const panel = section || 'overview'
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [load, setLoad] = useState(0)
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    let stale = false,
      timer: number
    const abort = new AbortController()
    async function poll() {
      try {
        const next = await api<Snapshot>(url(id), { signal: abort.signal })
        if (stale) return
        setData(next)
        if (['PROCESSING', 'CREATED', 'VALIDATING', 'RETRYING'].includes(next.status))
          timer = window.setTimeout(poll, 300)
      } catch (e) {
        if (!stale) setError((e as Error).message)
      }
    }
    poll()
    return () => {
      mounted.current = false
      stale = true
      clearTimeout(timer)
      abort.abort()
    }
  }, [id, load])
  function select(k: string) {
    if (k === 'history') {
      go('history')
      return
    }
    setError('')
    go('case/' + id + '/' + k)
  }
  function refresh() {
    setData(undefined)
    setError('')
    setLoad((n) => n + 1)
  }
  function resume() {
    select('overview')
    refresh()
  }
  const send: Send = async (text, params = {}) => {
    if (busy || !data) return false
    setBusy(true)
    setError('')
    try {
      if (
        data.status.startsWith('WAITING') &&
        !params.live &&
        !params.edition &&
        /\b(m\d{3}|s\d{3}|MRI|physiotherapy|knee surgery|hip replacement|acl reconstruction|bill (is )?\d+)\b/i.test(
          text,
        ) &&
        !text.includes('?')
      ) {
        const body = new FormData()
        body.set(
          'request',
          JSON.stringify({
            ...data.request,
            note: text,
            conversation: true,
            mode: 'local',
            consent: false,
          }),
        )
        body.set('revision', String(data.revision))
        await api(url(id), { method: 'POST', body })
        if (mounted.current) resume()
      } else {
        const result = await api<Snapshot>(
          url(id) + '/turn',
          post({ revision: data.revision, turn: data.messages.length, text, ...params }),
        )
        if (mounted.current) setData(result)
      }
      return true
    } catch (e) {
      setError((e as Error).message)
      return false
    } finally {
      setBusy(false)
    }
  }
  const waiting = data?.status.startsWith('WAITING')
  const ready = data?.status === 'COMPLETED'
  const hasMoney = ready && !!data.totals
  const active =
    data && !['FAILED', 'CANCELLED', 'REQUIRES_REVIEW'].includes(data.status) && !ready && !waiting
  const statement =
    waiting &&
    data?.records?.some((r) => r.fields.some((f) => f.field === 'eligible')) &&
    !data.request.entries[0].member_id &&
    data.findings?.every(
      (f) =>
        ['member_id', 'treatment', 'bill'].includes(f.field) ||
        f.reason === 'Document type needs review.',
    ) &&
    data.records.every((r) => r.fields.every((f) => f.field in labels))
  const editable = (waiting || ready) && data!.revision < 3
  return (
    <div className="stack casepage">
      <div className="row">
        <button className="back" onClick={() => go('home')}>
          <ArrowLeft size={16} />
          Back home
        </button>
        <button className="link" onClick={() => go('coordination')}>
          New case
        </button>
      </div>
      {error && (
        <div role="alert" className="alert">
          {error}
          <button onClick={refresh}>Refresh case</button>
        </div>
      )}
      {!data && !error && (
        <div className="card skeleton" role="status">
          Opening analysis…
        </div>
      )}
      {data && (
        <>
          <div className="row">
            <div>
              <small>
                {data.request?.sample ? 'Sample · ' : ''}
                {data.request?.mode === 'live' ? 'Gemini planning' : 'Local analysis'} · {id.slice(0, 8)}
              </small>
              <h1>{data.title || 'Your analysis'}</h1>
            </div>
            <span className="badge" role="status">
              {ready ? 'Analysis complete' : format(data.status)}
            </span>
          </div>
          {data.corrections?.map((c) => (
            <small key={c.revision}>
              Revision {c.revision} · {c.source}
            </small>
          ))}
          {active || !data.messages ? (
            <>
              {!active && (
                <div className="alert">
                  Analysis stopped safely. Review the activity and start a new case.
                </div>
              )}
              <Activity v={data} />
            </>
          ) : (
            <>
              <nav className="tabs" aria-label="Analysis pages">
                {Object.keys(tabs)
                  .filter(
                    (k) =>
                      k !== 'history' &&
                      k !== 'compare' &&
                      (!['financial', 'outputs'].includes(k) || hasMoney) &&
                      (k !== 'edit' || editable),
                  )
                  .map((k) => (
                    <button
                      key={k}
                      aria-current={panel === k ? 'page' : undefined}
                      disabled={busy}
                      onClick={() => select(k)}
                    >
                      {tabs[k]}
                    </button>
                  ))}
              </nav>
              {data.scenario && (
                <div className="hold row">
                  <b>
                    Hypothetical ·{' '}
                    {Object.entries(data.scenario.change)
                      .filter(([, x]) => x !== false)
                      .map(([k, x]) =>
                        k === 'primary_only'
                          ? 'Primary only'
                          : k === 'coinsurance_bps'
                            ? 'Coinsurance ' + Number(x) / 100 + '%'
                            : k === 'increase'
                              ? 'Bill increase ' + x + '%'
                              : format(k) + ' ' + (typeof x === 'number' ? money(x) : x),
                      )
                      .join(' · ')}
                  </b>
                  <button
                    className="outline"
                    disabled={busy}
                    onClick={() => send('Restore original calculation')}
                  >
                    Restore original
                  </button>
                </div>
              )}
              {data.findings?.length && !statement ? (
                <div className="hold">
                  <b>Review required before release</b>
                  {data.findings.map((f, i) => (
                    <div key={i}>
                      {f.document ? 'Document ' + f.document + ' · ' : ''}
                      {f.reason} {f.evidence.join(' · ')}
                    </div>
                  ))}
                  {data.findings.some((f) => f.reason.includes('laterality')) && (
                    <p>
                      Check the treatment side on both records. Upload a corrected set with both sources.
                      {data.request.sample && (
                        <>
                          {' '}
                          Demo files ·{' '}
                          <a href="/samples/clinical/corrected.pdf" download>
                            Corrected MRI
                          </a>{' '}
                          and{' '}
                          <a href="/samples/clinical/estimate.pdf" download>
                            estimate
                          </a>
                        </>
                      )}
                    </p>
                  )}
                  {!editable && <p>This case requires review. Outputs are locked.</p>}
                </div>
              ) : null}
              {panel === 'activity' ? (
                <Activity v={data} />
              ) : panel === 'evidence' ? (
                <Evidence v={data} />
              ) : panel === 'policy' ? (
                <Policy v={data} />
              ) : panel === 'chat' ? (
                <Conversation v={data} select={select} send={send} busy={busy} />
              ) : panel === 'outputs' ? (
                <Outputs v={data} />
              ) : ['compare', 'single'].includes(panel) && hasMoney ? (
                <Compare single={panel === 'single'} v={data} send={send} busy={busy} />
              ) : panel === 'edit' && editable ? (
                <Home mode="edit" view={data} onResume={resume} />
              ) : hasMoney ? (
                <Financial
                  key={JSON.stringify(data.scenario?.change)}
                  v={data}
                  select={select}
                  detailed={panel === 'financial'}
                />
              ) : statement ? (
                <Statement v={data} complete={complete} />
              ) : (
                <>
                  {waiting && <Home mode="edit" view={data} onResume={resume} />}
                  {ready && <Conversation v={data} select={select} send={send} busy={busy} />}
                  {!!data.records?.length && <Evidence v={data} />}
                  {!!data.sources?.some((g) => g.length) && <Policy v={data} />}
                  {!ready && <Activity v={data} />}
                </>
              )}
            </>
          )}
        </>
      )}
    </div>
  )
}
