import { useState } from 'react'
import { CheckCircle2, ChevronRight, FileText } from 'lucide-react'
import { type Snapshot, type Clauses, format, money, url, post, api } from './caseApi'
export function Citations({ clauses }: { clauses?: Clauses }) {
  if (!clauses?.evidence?.length) return null
  const m = clauses.metadata
  return (
    <div className="stack">
      <h3>{m.title}</h3>
      <small>
        {m.insurer} · {m.product} · {m.version} · Policy wording only
      </small>
      {clauses.evidence.map((c, i) => (
        <div className="citation" key={i}>
          <a
            href={'/api/intelligence/policies/' + c.document + '/source#page=' + c.page}
            target="_blank"
            rel="noreferrer"
          >
            Open page {c.page} · Clause {c.clause}
          </a>
          <p>{c.quote}</p>
        </div>
      ))}
    </div>
  )
}
export function Policy({ v }: { v: Snapshot }) {
  return (
    <section className="card stack">
      <h2>Policy references</h2>
      <Citations clauses={v.clauses} />
      {!!v.sources?.some((g) => g.length) && (
        <>
          <p>
            Campus-v1 · synthetic schedules from mock insurers. These references have no original PDF or
            real product authority.
          </p>
          <div className="citation">
            <b>M1 · Payer priority</b>
            <p>
              Employee plan first. The dependent plan contributes up to the unpaid eligible balance under
              the assessment rule.
            </p>
            <b>T1 · Eligibility</b>
            <p>2026 plan year. A 30-day waiting period applies. Cosmetic services are excluded.</p>
            <b>B1 / B2 · Benefits and visit limits</b>
            <p>
              Each plan applies its remaining deductible, fixed copay and coinsurance to the eligible
              expense. OOP relief comes before cover and service limits.
            </p>
          </div>
          {v.sources.flatMap((group) =>
            group.map((p) => (
              <details key={p.source}>
                <summary>
                  <ChevronRight size={16} />
                  {p.patient} · {p.issuer} · {p.status}
                </summary>
                <p>
                  {p.terms.relationship} · {p.waiting_days} days waiting · Excludes {p.exclusion}
                </p>
                <p>
                  Annual limit {money(p.terms.limit)} · Used {money(p.terms.used)} · Deductible{' '}
                  {money(p.terms.deductible)} · Consumed {money(p.terms.deductible_used)} · Copay{' '}
                  {money(p.terms.copay)} · Coinsurance {p.terms.coinsurance_bps / 100}% · OOP cap{' '}
                  {p.terms.oop === null ? 'None' : money(p.terms.oop)} · Treatment limit{' '}
                  {money(p.terms.sublimit)}
                </p>
                <small>{p.source}</small>
              </details>
            )),
          )}
        </>
      )}
      {!v.clauses?.evidence && !v.sources?.some((g) => g.length) && (
        <p>No verified policy evidence yet. Select a wording edition in the assistant.</p>
      )}
    </section>
  )
}
const kinds = [
  'settlement_letter',
  'insurance_card',
  'policy',
  'discharge_summary',
  'mri_report',
  'prescription',
  'diagnostic_report',
  'surgery_estimate',
  'physiotherapy_invoice',
  'itemized_bill',
  'hospital_invoice',
]
export function Evidence({ v }: { v: Snapshot }) {
  const [labels, setLabels] = useState(v.labels)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  return (
    <section className="card stack">
      <h2>Documents and evidence</h2>
      <p>
        Check extracted values against the original, especially OCR. Category changes only label the
        record. Replace incorrect evidence to change a calculation.
      </p>
      {err && (
        <div role="alert" className="alert">
          {err}
        </div>
      )}
      {v.records?.map((r, i) => (
        <article className="stack member" key={i}>
          <div className="row">
            <h3>
              Document {i + 1} · {format(r.kind)}
              {v.document_groups?.map((ids, index) =>
                ids.includes(i + 1) && v.resolved[index]?.member_id ? (
                  <small key={index}> · {v.resolved[index].member_id}</small>
                ) : null,
              )}
            </h3>
            <a
              href={url(v.case_id) + '/source/' + (i + 1) + '?revision=' + v.revision}
              target="_blank"
              rel="noreferrer"
            >
              Preview original
            </a>
          </div>
          <label>
            Category {labels[i + 1] ? '· user correction' : '· detected'}
            <select
              disabled={busy}
              value={labels[i + 1] || r.kind}
              onChange={async (e) => {
                const kind = e.target.value
                setBusy(true)
                setErr('')
                try {
                  await api(
                    url(v.case_id) + '/metadata',
                    post({ revision: v.revision, document: i + 1, kind }),
                  )
                  setLabels({ ...labels, [i + 1]: kind })
                } catch (e) {
                  setErr((e as Error).message)
                } finally {
                  setBusy(false)
                }
              }}
            >
              {[...new Set([r.kind, ...kinds])].map((k) => (
                <option key={k} value={k}>
                  {format(k)}
                </option>
              ))}
            </select>
          </label>
          {r.fields.map((f, j) => (
            <div key={j}>
              <div className="row">
                <b>
                  {format(f.field)} · {f.paise === null ? f.value : money(f.paise)}
                </b>
                <small>
                  Page {f.page} · {f.method}
                </small>
              </div>
              <small>{f.quote}</small>
            </div>
          ))}
        </article>
      ))}
      {!v.records?.length && (
        <div className="inline">
          <FileText size={17} />
          No readable attachments in this revision.
        </div>
      )}
      {v.request.entries.map((r, i) => (
        <small key={i}>
          Entered details · {r.member_id || 'No typed ID'} · {r.treatment || 'No typed treatment'}{' '}
          {r.bill && money(r.bill.gross)} {r.schedule && ' · Schedule ' + r.schedule}
        </small>
      ))}
      {v.codes?.map((c, i) => (
        <article className="stack" key={i}>
          <b>
            Review-only suggestion · {c.system} {c.code}
          </b>
          <span>
            Document {c.document} · Page {c.page} · “{c.quote}”
          </span>
          <small>
            {c.source} · {c.version}
          </small>
          <small>
            {c.caution} Verify with a qualified coder. This suggestion does not affect the estimate.
          </small>
        </article>
      ))}
      {v.corrections?.map((c) => (
        <small key={c.revision}>
          Correction {c.revision} · {c.fields.map(format).join(', ')}{' '}
          {c.replaced_documents && ' · Replaced evidence set'}
        </small>
      ))}
    </section>
  )
}
const actions: Record<string, string> = {
  classify_intent: 'Understanding your question',
  extract: 'Reading your records',
  suggest: 'Checking medical codes',
  benefits: 'Checking membership and benefits',
  clauses: 'Retrieving policy clauses',
  check_evidence: 'Checking for conflicting evidence',
  estimate: 'Calculating insurer contributions',
  reconcile: 'Verifying the calculation',
  explain: 'Preparing your results',
  plan: 'Planning with Gemini',
  follow_up: 'Classifying a follow-up',
  preprocess: 'Preparing the scan',
}
export function Activity({ v }: { v: Snapshot }) {
  const events = v.events || [],
    done = events.filter((e) => e.status !== 'started')
  const current = events.at(-1)
  const pending = v.plan?.actions.filter(
    (a) =>
      !done.some(
        (e) =>
          e.revision === v.revision &&
          e.tool ===
            (
              {
                documents: 'extract',
                coding: 'suggest',
                insurance: 'benefits',
                policy: 'clauses',
                calculate: 'estimate',
                draft: 'explain',
                checklist: 'explain',
              } as Record<string, string>
            )[a] &&
          e.status === 'checked',
      ),
  )
  return (
    <section className="card stack">
      <div className="row">
        <h2>Agent activity</h2>
        <span role="status" className="badge">
          {format(v.status)}
        </span>
      </div>
      {current?.status === 'started' && <p role="status">{actions[current.tool] || current.tool}…</p>}
      {!!pending?.length && <small>Pending · {pending.join(' · ')}</small>}
      {done.map((e, i) => (
        <div key={i} className="event">
          {e.failure || e.decision === 'hold' ? <b>!</b> : <CheckCircle2 size={17} />}
          <div>
            {actions[e.tool] || format(e.tool)}
            <small>
              {e.agent} · {e.failure || e.decision || e.status}
              {e.retry ? ' · retry ' + e.retry : ''}
            </small>
          </div>
          <small>{e.duration_ms !== undefined && e.duration_ms + ' ms'}</small>
        </div>
      ))}
      <details>
        <summary>
          <ChevronRight size={16} />
          Technical activity
        </summary>
        {events.map((e, i) => (
          <p key={i}>
            {e.started} · {e.agent} / {e.tool} · {e.mode || 'local'} · {e.status} · {e.evidence}{' '}
            {e.failure} {e.decision}
          </p>
        ))}
      </details>
    </section>
  )
}
