import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ArrowRight,
  Copy,
  MessagesSquare,
  ScanSearch,
  Building2,
  Check,
  ClipboardList,
  FileText,
  LockKeyhole,
  LogOut,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  X,
  BookOpenCheck,
  ListChecks,
  Eye,
  EyeOff,
  UserPlus,
  Users,
} from 'lucide-react'
import { Outcome, type Result } from './Guided'
import type { Go } from './Support'
import { ClaimSteps } from './ClaimSteps'
import './group.css'

type Person = { name: string; email: string; member: string }
type Invite = { email: string; token: string }
type Edition = { id: string; product: string; insurer: string; version: string; profile: string }
type Company = Omit<Edition, 'id' | 'profile'> & {
  id: number
  edition: string
  reference: string
  name: string
  start: string
  end: string
  limit_paise: number | null
  terms: string
}
type Review = {
  id: number
  reference: string
  edition: string
  company: string
  name: string
  member: string
  date: string
  amount: number | null
  treatment: string
  question: string
  reply: string | null
  citations: { page: number }[]
  created: number
}
type Session = {
  setup: boolean
  user: { id: number; name: string; email: string; role: 'insurer' | 'hr' | 'employee' } | null
  company: Company
  companies: (Company & { hr: string; hr_id: number; activated: number; employees: number })[]
  editions: Edition[]
  members: { id: number; user: number; name: string; member: string; relation: string }[]
  roster: (Person & { id: number; disabled: number; activated: number })[]
  reviews: Review[]
}
type ResponseData = { invites?: Invite[]; people?: Person[] }
type Action = (
  path: string,
  body: object,
  success?: (data: ResponseData) => void,
  failure?: (message: string) => void,
) => Promise<void>
const base = '/api/records/group/'
const headers = { 'X-ClaimDesk': 'group' }
const money = (n: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: n % 100 ? 2 : 0,
  }).format(n / 100)
const displayDate = (value: string) =>
  new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(value))
const source = (id: string, page = 1) => '/api/intelligence/policies/' + id + '/source#page=' + page
const fields = (event: FormEvent<HTMLFormElement>) => {
  event.preventDefault()
  return Object.fromEntries(new FormData(event.currentTarget))
}
async function api<T>(path: string, body?: object, account?: number): Promise<T> {
  const multipart = body instanceof FormData
  const requestHeaders = new Headers(headers)
  if (account !== undefined) requestHeaders.set('X-Group-Account', String(account))
  if (body && !multipart) requestHeaders.set('Content-Type', 'application/json')
  const res = await fetch(base + path, {
    method: body ? 'POST' : 'GET',
    headers: requestHeaders,
    body: multipart ? body : body ? JSON.stringify(body) : undefined,
    cache: 'no-store',
  })
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) {
    if (res.status === 401) window.location.reload()
    throw Error(data?.detail || 'Could not reach the group workspace. Check the local server.')
  }
  return data
}

function Access({ setup, act, go }: { setup: boolean; act: Action; go: Go }) {
  const [showPassword, setShowPassword] = useState(false)
  const [loginError, setLoginError] = useState('')
  const [email, setEmail] = useState('')
  function switchMode(invited: boolean) {
    setShowPassword(false)
    setLoginError('')
    setActivate(invited)
  }
  const [activate, setActivate] = useState(false)
  const action = setup ? 'setup' : activate ? 'activate' : 'login'
  const title = setup ? 'Create the first administrator' : activate ? 'Activate your account' : 'Sign in'
  return (
    <div className="gp-login">
      <div className="stack">
        <span className="sp-eyebrow">
          <Building2 size={18} /> Group insurance
        </span>
        <h1>{setup ? 'Connect a company to its health plan.' : 'Your workplace health plan'}</h1>
        <p>
          {setup
            ? 'Set up insurance operations on this device. Then assign a policy to a company and invite its HR administrator.'
            : 'Use your work email to open the right workspace for your role.'}
        </p>
        <div className="gp-steps">
          {[
            [ShieldCheck, 'Employees', 'Check your plan privately or ask an officer to review it.'],
            [Users, 'HR teams', 'Invite employees and enroll family members.'],
            [
              Building2,
              'Insurance officers',
              'Assign plans, check policy evidence and reply to employees.',
            ],
          ].map(([Icon, title, desc]) => (
            <div key={String(title)}>
              <Icon size={20} />
              <span>
                <b>{String(title)}</b>
                <small>{String(desc)}</small>
              </span>
            </div>
          ))}
        </div>
        <div className="gp-public">
          <span>No workplace account?</span>
          <button type="button" className="gc-link" onClick={() => go('library')}>
            Search public policies <ArrowRight size={16} />
          </button>
        </div>
      </div>
      <form
        key={action}
        className="card stack"
        onSubmit={(e) => {
          setLoginError('')
          act(action, fields(e), undefined, setLoginError)
        }}
      >
        {!setup && (
          <div className="gc-mode">
            <button type="button" aria-pressed={!activate} onClick={() => switchMode(false)}>
              Sign in
            </button>
            <button type="button" aria-pressed={activate} onClick={() => switchMode(true)}>
              Use invitation
            </button>
          </div>
        )}
        <h2>{action === 'login' ? 'Welcome back' : title}</h2>
        {!setup && (
          <p>
            {activate
              ? 'Enter the code from your workplace and choose a password.'
              : 'First time here? Select Use invitation and enter the code from your administrator.'}
          </p>
        )}
        <label>
          Work email
          <input
            name="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@company.com"
            autoComplete="username"
            required
            maxLength={254}
          />
        </label>
        {activate && (
          <label>
            One-time invitation code
            <input required name="token" autoComplete="off" minLength={20} maxLength={100} />
          </label>
        )}
        <div className="gp-pass">
          <label htmlFor="gp-password">{setup || activate ? 'Choose a password' : 'Password'}</label>
          <div>
            <input
              id="gp-password"
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete={activate || setup ? 'new-password' : 'current-password'}
              required
              minLength={12}
              maxLength={128}
            />
            <button
              type="button"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              onClick={() => setShowPassword((v) => !v)}
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
          {(activate || setup) && <small>Use at least 12 characters and a unique password.</small>}
        </div>
        {loginError && (
          <div className="alert" role="alert">
            {loginError}
          </div>
        )}
        <button className="primary">
          {setup ? 'Create administrator' : title}
          <ArrowRight size={18} />
        </button>
        <small>
          <LockKeyhole size={14} /> Local workspace. Accounts and enrollment stay on this computer. No
          email is sent.
        </small>
      </form>
    </div>
  )
}

function Policy({ plan: p }: { plan: Company }) {
  return (
    <section className="card stack gp-policy">
      <div className="inline">
        <ShieldCheck size={19} />
        <b>{p.name}</b>
      </div>
      <div>
        <h2>{p.product}</h2>
        <p>{p.insurer}</p>
      </div>
      <div>
        <small>Plan limit (sum insured)</small>
        <strong>{p.limit_paise === null ? 'Unconfirmed' : money(p.limit_paise)}</strong>
        <small>We can’t see how much of this limit remains.</small>
      </div>
      <div>
        <b>
          {displayDate(p.start)} – {displayDate(p.end)}
        </b>
        <small>Group policy · {p.reference}</small>
      </div>
      {p.terms && (
        <div className="gp-note">
          <b>Administrator’s schedule notes</b>
          <p>{p.terms}</p>
        </div>
      )}
      <a href={source(p.edition)} target="_blank" rel="noreferrer">
        <FileText size={15} /> Policy wording · {p.version}
      </a>
    </section>
  )
}

type Brief = {
  route: { kind: string; setting: string; title: string; action: string; ask: string }
  model: string
  direct_match: boolean
  findings: {
    kind: string
    title: string
    message: string
    sources: { page: number; quote: string; clause: string | null }[]
  }[]
  tasks: string[]
  trail: string[]
  draft: string
}

type Guide = Pick<Brief, 'route' | 'findings' | 'direct_match'>
type MemberResult = Result & { review_id?: number; guidance?: Guide }
function FindingList({ brief, edition }: { brief: Guide; edition: string }) {
  return (
    <>
      {brief.findings.map((f, i) => (
        <section className="gp-finding" key={i}>
          <b>{f.title}</b>
          <p>{f.message}</p>
          <details>
            <summary>
              View evidence · {Array.from(new Set(f.sources.map((s) => 'p. ' + s.page))).join(', ')}
            </summary>
            {f.sources.map((s, j) => (
              <div key={j}>
                <a href={source(edition, s.page)} target="_blank" rel="noreferrer">
                  Open page {s.page}
                  {s.clause?.includes('.') ? ' · § ' + s.clause : ''}
                </a>
                <blockquote>{s.quote}</blockquote>
              </div>
            ))}
          </details>
        </section>
      ))}
    </>
  )
}

function MemberFindings({ guide, edition }: { guide: Guide; edition: string }) {
  const priority =
    guide.route.kind === 'reimbursement'
      ? 'documents'
      : guide.route.kind === 'cashless'
        ? 'cashless'
        : guide.route.kind === 'outpatient'
          ? 'expenses'
          : 'wait'
  const first = guide.findings.find((f) => f.kind === priority) ?? guide.findings[0]
  if (!first) return null
  const rest = guide.findings.filter((f) => f !== first)
  return (
    <>
      <FindingList brief={{ ...guide, findings: [first] }} edition={edition} />
      {!!rest.length && (
        <details className="gp-more">
          <summary>More policy details ({rest.length})</summary>
          <div className="stack">
            <FindingList brief={{ ...guide, findings: rest }} edition={edition} />
          </div>
        </details>
      )}
    </>
  )
}

function MemberGuide({ guide, report, plan }: { guide: Guide; report: Result; plan: Company }) {
  const { route } = guide
  const [message, setMessage] = useState(route.ask)
  const [feedback, setFeedback] = useState('')
  const question = useRef<HTMLTextAreaElement>(null)
  async function copy() {
    try {
      await navigator.clipboard.writeText(message)
      setFeedback('Copied. Nothing was sent.')
    } catch {
      question.current?.select()
      setFeedback('Text selected. Press Ctrl+C to copy.')
    }
  }
  const routes: Record<string, [string, string]> = {
    cashless: ['Cashless care', 'Ask the hospital desk'],
    reimbursement: ['Reimbursement', 'Ask the insurer'],
    outpatient: ['Clinic visit', 'Ask your benefits team'],
    alternative: ['Payment options', 'Ask the insurer'],
    clarify: ['Your options', 'Ask your benefits team'],
  }
  const [routeName, ask] = routes[route.kind] ?? routes.clarify
  return (
    <section className="stack gp-outcome">
      <div className="gp-answer">
        <div className="gp-recommend">
          <div className="gp-lead">
            <div className="inline">
              <Sparkles size={16} />
              {routeName} · {plan.product}
            </div>
            <h2>{route.title}</h2>
            <p>{route.action}</p>
          </div>
          <dl className="gp-estimate">
            <div>
              <dt>Reported cost</dt>
              <dd>{report.amount === null ? 'Not entered' : money(report.amount)}</dd>
            </div>
            <div>
              <dt>Plan limit</dt>
              <dd>{plan.limit_paise === null ? 'Unconfirmed' : money(plan.limit_paise)}</dd>
            </div>
            <div>
              <dt>Your share</dt>
              <dd>Unknown</dd>
              <dd className="gp-caption">We can’t see an insurer decision.</dd>
            </div>
          </dl>
        </div>
        {!(route.kind === 'clarify' && guide.findings.some((f) => f.kind === 'wait')) && (
          <ClaimSteps kind={route.kind} />
        )}
      </div>
      <div className="gc-columns">
        <section className="card stack gp-guide">
          <div>
            <h2 className="inline">
              <BookOpenCheck size={20} />
              What your policy says
            </h2>
            <p>
              {plan.product} ·{' '}
              <a href={source(plan.edition)} target="_blank" rel="noreferrer">
                Open policy
              </a>
            </p>
          </div>
          {!guide.findings.length ? (
            <p>We couldn’t verify a relevant clause. Ask the insurer which benefit applies.</p>
          ) : (
            !guide.direct_match && (
              <small>
                These are general terms. An illness can fall under a hospital benefit even if the policy
                doesn’t name it.
              </small>
            )
          )}
          <MemberFindings guide={guide} edition={plan.edition} />
        </section>
        <aside className="stack">
          <section className="card stack gp-script">
            <h2 className="inline">
              <MessagesSquare size={20} />
              {ask}
            </h2>
            <textarea
              ref={question}
              aria-label="Question to copy"
              rows={4}
              value={message}
              onChange={(e) => {
                setMessage(e.target.value)
                setFeedback('')
              }}
            />
            <button className="primary" disabled={!message.trim()} type="button" onClick={copy}>
              <Copy size={16} />
              Copy question
            </button>
            <small role="status">
              {feedback || 'You can edit this before copying. Nothing is sent.'}
            </small>
          </section>
          <section className="card stack gp-status">
            <div>
              <b className="inline">
                <Check size={17} />
                Date matches the group plan
              </b>
              <p>
                {report.date && displayDate(report.date)} falls within {displayDate(plan.start)} –{' '}
                {displayDate(plan.end)}.
              </p>
            </div>
            <div>
              <b className="inline">
                <ScanSearch size={17} />
                Insurer confirmation needed
              </b>
              <p>
                We can’t see your remaining cover or an approved amount. The plan limit alone can’t tell
                you what you’ll pay.
              </p>
            </div>
          </section>
        </aside>
      </div>
    </section>
  )
}

function OfficerReply({
  r,
  act,
  account,
  plan,
}: {
  r: Review
  act: Action
  account: number
  plan?: Company
}) {
  const panel = useRef<HTMLDialogElement>(null)
  const [brief, setBrief] = useState<Brief>()
  const [draft, setDraft] = useState('')
  const [confirmed, setConfirmed] = useState(false)
  const [edited, setEdited] = useState(false)
  const [error, setError] = useState('')
  const [postError, setPostError] = useState('')
  const [loading, setLoading] = useState(false)
  const [posting, setPosting] = useState(false)
  async function openReview() {
    if (loading || posting) return
    if (!panel.current?.open) panel.current?.showModal()
    setConfirmed(false)
    setPostError('')
    setLoading(true)
    setError('')
    setBrief(undefined)
    if (!edited) setDraft('')
    try {
      const result = await api<Brief>('investigate', { id: r.id }, account)
      setBrief(result)
      if (!edited) setDraft(result.draft)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }
  async function post(e: FormEvent) {
    e.preventDefault()
    if (!confirmed || !draft.trim() || posting || loading) return
    setPosting(true)
    setPostError('')
    try {
      await act(
        'reply',
        { id: r.id, reply: draft.trim(), reviewed: confirmed },
        () => panel.current?.close(),
        (message) => {
          setPostError(message)
          setConfirmed(false)
        },
      )
    } finally {
      setPosting(false)
    }
  }
  return (
    <>
      <button className="primary gp-review-btn" disabled={loading || posting} onClick={openReview}>
        <Sparkles size={16} />
        {loading ? 'Checking policy…' : edited ? 'Resume review' : 'Review with AI'}
      </button>
      <dialog
        ref={panel}
        className="gp-research"
        aria-label="Policy investigation"
        onCancel={(e) => {
          if (posting) e.preventDefault()
        }}
      >
        <div className="row gp-research-top">
          <div>
            <span className="inline">
              <ClipboardList size={16} /> Review #{r.id} · {r.company}
            </span>
            <h2>{r.treatment}</h2>
          </div>
          <button
            type="button"
            disabled={posting}
            className="outline"
            aria-label="Close investigation"
            onClick={() => panel.current?.close()}
          >
            <X size={18} />
          </button>
        </div>
        {loading ? (
          <div className="gp-work" role="status">
            <progress />
            Checking the assigned plan and preparing a reply…
          </div>
        ) : (
          <div className="gp-analysis">
            <div className="gp-context">
              <div>
                <h3>
                  {r.name} <small>{r.member}</small>
                </h3>
                <small>
                  {displayDate(r.date)} ·{' '}
                  {r.amount === null ? 'Cost not supplied' : 'Reported cost ' + money(r.amount)}
                </small>
              </div>
              <p className="gp-question">
                {r.question || 'Please check the coverage requirements for this treatment.'}
              </p>
              {brief && (
                <div className="gp-priority">
                  <b>
                    <ListChecks size={17} />
                    Check first
                  </b>
                  <p>{brief.tasks[0]}</p>
                </div>
              )}
              {error && (
                <div role="alert" className="gp-priority">
                  <p>{error} You can write a manual response.</p>
                  <button className="gc-link" onClick={openReview}>
                    Retry check
                  </button>
                </div>
              )}
              <div className="gp-reference">
                {brief && (
                  <details>
                    <summary>
                      Policy evidence{' '}
                      <span>
                        {brief.findings.length} {brief.findings.length === 1 ? 'finding' : 'findings'}
                      </span>
                    </summary>
                    <div>
                      {!brief.direct_match && <p>Coverage needs confirmation</p>}
                      {!brief.findings.length ? (
                        <p>No matching passage was verified. Check the original wording.</p>
                      ) : (
                        <FindingList brief={brief} edition={r.edition} />
                      )}
                    </div>
                  </details>
                )}
                <details>
                  <summary>Plan and remaining checks</summary>
                  <div>
                    <a href={source(r.edition)} target="_blank" rel="noreferrer">
                      {plan?.product || 'Policy wording'} · {r.reference}
                    </a>
                    {plan && (
                      <>
                        <p>
                          {plan.version} · {displayDate(plan.start)} – {displayDate(plan.end)}
                        </p>
                        <p>
                          Plan limit ·{' '}
                          {plan.limit_paise === null ? 'Unconfirmed' : money(plan.limit_paise)}.
                          Remaining balance unknown.
                        </p>
                        {plan.terms && <p>Employer notes · {plan.terms}</p>}
                      </>
                    )}
                    {brief && (
                      <ul>
                        {brief.tasks.slice(1).map((t) => (
                          <li key={t}>{t}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </details>
                {brief && (
                  <details className="gp-trail">
                    <summary>How AI checked this</summary>
                    <ol>
                      {brief.trail.map((t) => (
                        <li key={t}>{t}</li>
                      ))}
                    </ol>
                    <small>{brief.model} · Local search and rule-based drafting</small>
                  </details>
                )}
              </div>
            </div>
            <form onSubmit={post} className="gp-compose">
              <div className="row">
                <h3>
                  <MessagesSquare size={18} />
                  Reply to {r.name}
                </h3>
                <small>{draft.length}/1200</small>
              </div>
              <textarea
                aria-label="Draft for employee"
                maxLength={1200}
                required
                rows={11}
                value={draft}
                disabled={posting}
                placeholder="Write a response to the employee…"
                onChange={(e) => {
                  setDraft(e.target.value)
                  setEdited(true)
                  setConfirmed(false)
                }}
              />
              <label className="gp-choice">
                <input
                  type="checkbox"
                  required
                  checked={confirmed}
                  disabled={posting || !draft.trim()}
                  onChange={(e) => setConfirmed(e.target.checked)}
                />
                I checked the evidence and reviewed this reply.
              </label>
              {postError && (
                <p role="alert" className="alert">
                  {postError}
                </p>
              )}
              <button className="primary" disabled={posting || !confirmed || !draft.trim()}>
                {posting ? 'Posting…' : 'Post response'}
                <ArrowRight size={16} />
              </button>
              <small>
                Only your reply is shared. This closes the review and does not approve a claim.
              </small>
            </form>
          </div>
        )}
      </dialog>
    </>
  )
}

function OfficerQueue({ data, act }: Props) {
  const open = data.reviews.filter((r) => !r.reply)
  const closed = data.reviews.filter((r) => r.reply)
  return (
    <section className="card stack gp-queue">
      <div className="row">
        <div>
          <h2>Coverage review queue</h2>
          {open.length > 0 && (
            <p>Open a request to check the plan and edit a suggested reply. Only you can post it.</p>
          )}
        </div>
        <span className="gp-pill">{open.length} open</span>
      </div>
      {!open.length && (
        <p>No requests waiting. Employees can send questions from their workplace plan.</p>
      )}
      {open.map((r) => (
        <article key={r.id} className="gp-case">
          <div>
            <b>
              #{r.id} · {r.treatment}
            </b>
            <small>
              {r.name} ({r.member}) · {r.company} · Care date {displayDate(r.date)}
            </small>
            <p>{r.question || 'Please check coverage for this treatment.'}</p>
            <small>
              {r.citations.length ? 'Policy references available' : 'Policy evidence needed'} · Original
              files stay private
            </small>
          </div>
          <div>
            <small>{r.amount === null ? 'Cost not supplied' : 'Reported cost'}</small>
            {r.amount !== null && <b>{money(r.amount)}</b>}
          </div>
          {data.user && (
            <OfficerReply
              r={r}
              act={act}
              account={data.user.id}
              plan={data.companies.find(
                (c) => c.name === r.company && c.edition === r.edition && c.reference === r.reference,
              )}
            />
          )}
        </article>
      ))}
      {closed.length > 0 && (
        <details className="gp-history">
          <summary>Answered requests · {closed.length}</summary>
          <div className="stack">
            {closed.map((r) => (
              <article key={r.id} className="gp-item stack">
                <b>
                  #{r.id} · {r.treatment} · {r.name} ({r.member})
                </b>
                <small>
                  {r.company} · {r.reference} · {displayDate(r.date)} ·{' '}
                  {r.amount === null ? 'Cost not supplied' : money(r.amount)}
                </small>
                {r.question && <p>{r.question}</p>}
                <div className="gp-note">
                  <b>Reviewer response</b>
                  <p>{r.reply}</p>
                </div>
                <PolicyPages review={r} />
              </article>
            ))}
          </div>
        </details>
      )}
    </section>
  )
}

function PolicyPages({ review: r }: { review: Review }) {
  return (
    <div className="inline">
      {r.citations.length ? (
        <details>
          <summary>Policy pages</summary>
          <div className="inline">
            {Array.from(new Set(r.citations.map((c) => c.page)))
              .sort((a, b) => a - b)
              .map((page) => (
                <a key={page} href={source(r.edition, page)} target="_blank" rel="noreferrer">
                  p. {page}
                </a>
              ))}
          </div>
        </details>
      ) : (
        <small>No matching passage. Check the full wording and employer schedule.</small>
      )}
    </div>
  )
}

function Reviews({ list }: { list: Review[] }) {
  return (
    <section className="card stack">
      <div className="row">
        <h2>My review requests</h2>
        <span className="gp-pill">{list.filter((r) => !r.reply).length} open</span>
      </div>
      {!list.length && (
        <p>Private checks stay with you. If you request a review, the reply appears here.</p>
      )}
      {list.map((r) => (
        <article className="gp-item stack" key={r.id}>
          <div className="row">
            <b>
              #{r.id} · {r.treatment}
            </b>
            <span className="gp-pill">{r.reply ? 'Answered' : 'Awaiting review'}</span>
          </div>
          <small>
            {r.company} · {r.reference} · {r.name} ({r.member})
          </small>
          <p>
            {displayDate(r.date)} · {r.amount === null ? 'No cost supplied' : money(r.amount)}
          </p>
          <p>{r.question || 'Please check the coverage requirements for this treatment.'}</p>
          <PolicyPages review={r} />
          {r.reply && (
            <div className="gp-note">
              <b>Reviewer response</b>
              <p>{r.reply}</p>
            </div>
          )}
        </article>
      ))}
      <small>
        Responses stay in this workspace. Only an authorized insurer can approve or settle a claim.
      </small>
    </section>
  )
}

type Props = { data: Session; act: Action }
function Operations({ data, act, go }: Props & { go: Go }) {
  const [adding, setAdding] = useState(!data.companies.length)
  return (
    <div className="stack">
      {data.companies.length > 0 && <OfficerQueue data={data} act={act} />}
      <div className="stack">
        <section className="card stack">
          <div className="row">
            <h2>Corporate clients · {data.companies.length}</h2>
            <button className="gc-link" onClick={() => setAdding(!adding)}>
              {adding ? 'Hide setup' : '+ Add company'}
            </button>
          </div>
          {adding && (
            <form
              className="stack"
              onSubmit={(e) => act('companies', fields(e), () => setAdding(false))}
            >
              <p>
                Use the issued group schedule for dates and benefits. The policy library supplies the
                general wording.
              </p>
              <div className="pair">
                <label>
                  Company name
                  <input name="name" required maxLength={100} />
                </label>
                <label>
                  HR administrator email
                  <input name="hr" required type="email" />
                </label>
              </div>
              <label>
                Policy edition
                <select name="edition" required defaultValue="">
                  <option value="" disabled>
                    Select insurer, product and version
                  </option>
                  {data.editions.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.insurer} · {p.product} · {p.version}
                    </option>
                  ))}
                </select>
              </label>
              <button className="gc-link" type="button" onClick={() => go('library')}>
                Open policy library
              </button>
              <div className="pair">
                <label>
                  Group policy reference
                  <input name="reference" required maxLength={100} />
                </label>
                <label>
                  Sum insured in INR (optional)
                  <input name="limit" inputMode="decimal" placeholder="Leave blank if unknown" />
                </label>
              </div>
              <div className="pair">
                <label>
                  Valid from
                  <input name="start" type="date" required />
                </label>
                <label>
                  Valid through
                  <input name="end" type="date" required />
                </label>
              </div>
              <label>
                Schedule notes (optional)
                <textarea
                  name="terms"
                  rows={3}
                  maxLength={1600}
                  placeholder="Reference the schedule page for benefits, exceptions or shared limits. Visible to members."
                />
              </label>
              <small>
                Check the edition and dates carefully. This creates one fixed schedule for the company.
              </small>
              <button className="primary">
                Create company & invite HR
                <ArrowRight size={17} />
              </button>
            </form>
          )}
          {data.companies.map((c) => (
            <details key={c.id} className="gp-item">
              <summary>
                {c.name} · {c.employees} enrolled · {c.activated ? 'HR active' : 'HR invited'}
              </summary>
              <div className="stack">
                <p>{c.hr}</p>
                {!c.activated && (
                  <button className="outline" onClick={() => act('invite', { id: c.hr_id })}>
                    Replace HR invitation
                  </button>
                )}
                <Policy plan={c} />
              </div>
            </details>
          ))}
        </section>
      </div>
    </div>
  )
}

function HR({ data, act }: Props) {
  const [rows, setRows] = useState<Person[]>([])
  const [confirm, setConfirm] = useState(0)
  return (
    <div className="gc-columns">
      <div className="stack">
        <section className="card stack">
          <h2>Enroll an employee</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              const form = e.currentTarget
              act('enroll', { people: [fields(e)] }, () => form.reset())
            }}
          >
            <div className="pair">
              <label>
                Employee name
                <input name="name" required maxLength={100} />
              </label>
              <label>
                Member ID
                <input name="member" required maxLength={64} />
              </label>
            </div>
            <label>
              Employee email
              <input type="email" name="email" required />
            </label>
            <button className="primary">
              <UserPlus size={17} /> Enroll & create invitation
            </button>
          </form>
          <details>
            <summary>Import a roster from Excel</summary>
            <div className="stack">
              <p>
                Save as CSV UTF-8 with the columns name, email, member. Up to 100 employees per batch.
                Keep IDs as text.
              </p>
              <a
                href="data:text/csv;charset=utf-8,name%2Cemail%2Cmember%0D%0A"
                download="claimdesk-roster.csv"
              >
                Download CSV headers
              </a>
              <input
                aria-label="Roster CSV"
                type="file"
                accept=".csv"
                onChange={(e) => {
                  setRows([])
                  const f = e.target.files?.[0]
                  if (!f) return
                  const body = new FormData()
                  body.set('file', f)
                  e.target.value = ''
                  act('roster', body, (d) => setRows(d.people || []))
                }}
              />
              {!!rows.length && (
                <>
                  <div className="gp-scroll">
                    {rows.map((p, i) => (
                      <p key={i}>
                        {p.name} · {p.email} · {p.member}
                      </p>
                    ))}
                  </div>
                  <button
                    className="outline"
                    onClick={() => act('enroll', { people: rows }, () => setRows([]))}
                  >
                    Confirm enrollment for {rows.length}
                  </button>
                </>
              )}
            </div>
          </details>
        </section>
        <section className="card stack">
          <h2>Employee roster · {data.roster.length}</h2>
          {!data.roster.length && (
            <p>Enroll someone above, then expand their record to add dependents.</p>
          )}
          {data.roster.map((p) => (
            <details key={p.id} className="gp-item">
              <summary>
                {p.name} · {p.member} · {p.disabled ? 'Disabled' : p.activated ? 'Active' : 'Invited'}
              </summary>
              <div className="stack">
                <small>{p.email}</small>
                {data.members
                  .filter((m) => m.user === p.id && m.relation !== 'Employee')
                  .map((m) => (
                    <p key={m.id}>
                      {m.relation} · {m.name} · {m.member}
                    </p>
                  ))}
                {!p.disabled && (
                  <>
                    {!p.activated && (
                      <button className="gc-link" onClick={() => act('invite', { id: p.id })}>
                        Replace invitation code
                      </button>
                    )}
                    <form
                      className="stack"
                      onSubmit={(e) => {
                        const f = e.currentTarget
                        act('dependents', { id: p.id, ...fields(e) }, () => f.reset())
                      }}
                    >
                      <label>
                        Dependent name
                        <input name="name" required maxLength={100} />
                      </label>
                      <div className="pair">
                        <label>
                          Dependent ID
                          <input name="member" required maxLength={64} />
                        </label>
                        <label>
                          Relationship
                          <select name="relation">
                            {['Parent', 'Spouse', 'Child', 'Other'].map((r) => (
                              <option key={r}>{r}</option>
                            ))}
                          </select>
                        </label>
                      </div>
                      <button className="outline">Add dependent</button>
                    </form>
                    {confirm === p.id ? (
                      <div className="stack">
                        <p>
                          This ends access for the employee and their dependents. Contact the insurer
                          separately about any policy change.
                        </p>
                        <div className="row">
                          <button className="outline" onClick={() => setConfirm(0)}>
                            Cancel
                          </button>
                          <button
                            className="gc-link"
                            onClick={() => act('disable', { id: p.id }, () => setConfirm(0))}
                          >
                            Confirm disable
                          </button>
                        </div>
                      </div>
                    ) : (
                      <button className="gc-link" onClick={() => setConfirm(p.id)}>
                        Disable account
                      </button>
                    )}
                  </>
                )}
              </div>
            </details>
          ))}
        </section>
      </div>
      <div className="stack">
        <Policy plan={data.company} />
        <p>HR manages enrollment. Employee questions, documents and reviewer replies remain private.</p>
      </div>
    </div>
  )
}

function Employee({ data, onReview }: { data: Session; onReview: () => Promise<void> }) {
  const [report, setReport] = useState<MemberResult>()
  const [share, setShare] = useState(false)
  const memberQuestion = useRef<HTMLTextAreaElement>(null)
  const [question, setQuestion] = useState('')
  const reply = report?.review_id && data.reviews.find((r) => r.id === report.review_id)?.reply
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [paid, setPaid] = useState(false)
  const [reset, setReset] = useState(0)
  async function check(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    setReport(undefined)
    setError('')
    setBusy(true)
    const f = new FormData(e.currentTarget)
    if (
      !String(f.get('question') ?? '').trim() &&
      !String(f.get('treatment') ?? '').trim() &&
      !(f.get('files') as File)?.size
    ) {
      setError('Enter a question or treatment so we know what to look for.')
      setBusy(false)
      window.scrollTo(0, 0)
      return
    }
    const body = new FormData()
    const files = f.getAll('files').filter((item): item is File => item instanceof File && !!item.name)
    for (const file of files) body.append('files', file)
    body.set(
      'request',
      JSON.stringify({
        member: Number(f.get('member')),
        date: f.get('date'),
        treatment: f.get('treatment'),
        question: f.get('question'),
        amount: f.get('amount'),
        share,
        statement: paid
          ? { eligible: f.get('eligible'), primary: f.get('primary'), confirmed: f.has('confirm') }
          : null,
      }),
    )
    try {
      const result = await api<MemberResult>('check', body, data.user?.id)
      setReport(result)
      setShare(false)
      if (result.review_id) await onReview()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
      window.scrollTo(0, 0)
    }
  }
  return (
    <>
      <div hidden={!!report} className="gc-columns">
        <form className="card gp-entryform" onSubmit={check} key={reset}>
          <fieldset disabled={busy} className="stack">
            <div>
              <h2>What would you like to check?</h2>
              <p>
                Tell us where you received care and whether you’ve paid. No bill or medical code is
                needed.
              </p>
            </div>
            {error && (
              <div role="alert" className="alert">
                {error}
              </div>
            )}
            <label>
              Your question
              <textarea
                name="question"
                ref={memberQuestion}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                maxLength={500}
                rows={3}
                placeholder="I’m in hospital with a fever. I haven’t paid yet. Can insurance pay the hospital directly?"
              />
            </label>
            {!question && (
              <div className="rc-prompts">
                <small>Start with</small>
                {[
                  [
                    'Planning care',
                    'I am planning a hospital stay. What should I check before admission?',
                  ],
                  [
                    'In hospital',
                    'I am in hospital and have not paid yet. Can my insurer pay the hospital directly?',
                  ],
                  [
                    'Already paid',
                    'I paid the full hospital bill. How do I claim reimbursement and which documents do I need?',
                  ],
                  ['Clinic visit', 'I had a clinic visit only. Does my plan include outpatient care?'],
                ].map(([title, text]) => (
                  <button
                    className="rc-example"
                    type="button"
                    key={title}
                    onClick={() => {
                      setQuestion(text)
                      memberQuestion.current?.focus()
                    }}
                  >
                    {title}
                  </button>
                ))}
              </div>
            )}
            <div className="pair">
              <label>
                Who needs care?
                <select name="member" required>
                  {data.members.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name} · {m.relation} · {m.member}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Treatment date
                <input
                  type="date"
                  name="date"
                  required
                  min={data.company.start}
                  max={data.company.end}
                />
                <small>
                  {displayDate(data.company.start)} – {displayDate(data.company.end)}
                </small>
              </label>
            </div>
            <div className="pair">
              <label>
                Treatment
                <input name="treatment" maxLength={100} placeholder="Optional for a general question" />
              </label>
              <label>
                Hospital cost in INR (optional)
                <input
                  name="amount"
                  inputMode="decimal"
                  maxLength={32}
                  placeholder="Leave blank if printed on the bill"
                />
              </label>
            </div>
            <details className="gp-optional">
              <summary>
                <FileText size={16} /> Add a bill or settlement statement <span>Optional</span>
              </summary>
              <div className="stack">
                <label>
                  Supporting records (optional)
                  <input
                    name="files"
                    type="file"
                    multiple
                    accept="application/pdf,image/jpeg,image/png"
                  />
                  <small>
                    One person. Up to three PDF, JPG or PNG files, 5 MB each, six pages combined. Checked
                    locally and discarded.
                  </small>
                </label>
                <label className="gp-choice">
                  <input type="checkbox" checked={paid} onChange={(e) => setPaid(e.target.checked)} />I
                  have the insurer’s settlement statement for this plan
                </label>
                {paid && (
                  <section className="gp-note stack">
                    <div className="pair">
                      <label>
                        Eligible amount (INR)
                        <input required name="eligible" inputMode="decimal" />
                      </label>
                      <label>
                        Insurer payment (INR)
                        <input required name="primary" inputMode="decimal" />
                      </label>
                    </div>
                    <label className="gp-choice">
                      <input required type="checkbox" name="confirm" />I verified both figures for this
                      bill. I want to calculate my remaining share under this plan.
                    </label>
                  </section>
                )}
              </div>
            </details>
            <label className="gp-choice gp-share">
              <input
                type="checkbox"
                name="share"
                checked={share}
                onChange={(e) => setShare(e.target.checked)}
              />
              <span>
                Request a review from insurance operations
                <small>
                  The officer sees the member, question, treatment, date, cost and policy references. HR
                  and the officer cannot see the files.
                </small>
              </span>
            </label>
            <button className="primary">
              {busy ? 'Checking your details and policy…' : 'Check assigned policy'}
              <ArrowRight size={18} />
            </button>
            <small className="gp-footnote">
              <LockKeyhole size={13} />{' '}
              {share
                ? 'A reviewer in this workspace will see your request.'
                : 'Private check · Only you see the result.'}{' '}
              No claim is filed.
            </small>
          </fieldset>
        </form>
        <div className="stack">
          <Policy plan={data.company} />
          <Reviews list={data.reviews} />
        </div>
      </div>
      {report && (
        <div className="stack">
          {report.review_id && (
            <div role="status" className="gp-success">
              {reply ? (
                <>
                  <b>Reply from insurance operations · Review #{report.review_id}</b>
                  <p>{reply}</p>
                </>
              ) : (
                <>
                  Review #{report.review_id} saved. Waiting for insurance operations. Select Refresh to
                  check for a reply here.
                </>
              )}
            </div>
          )}
          <Outcome
            data={report}
            groupStatement={!!report.cost}
            memberGuide={
              report.guidance && (
                <MemberGuide guide={report.guidance} plan={data.company} report={report} />
              )
            }
            edit={() => setReport(undefined)}
            start={() => {
              setPaid(false)
              setQuestion('')
              setReport(undefined)
              setReset((k) => k + 1)
            }}
          />
        </div>
      )}
    </>
  )
}

function Invitations({ list, close }: { list: Invite[]; close: () => void }) {
  const [copied, setCopied] = useState('')
  return (
    <section className="card stack gp-invites">
      <div className="row">
        <h2>Invitation codes · {list.length}</h2>
        <button className="gc-link" onClick={close}>
          Dismiss codes
        </button>
      </div>
      <p>
        Save each code now. Give it privately to the matching account holder. In Group insurance, choose{' '}
        <b>Use invitation</b> with the email and code. Each code works once within 48 hours. Nothing was
        emailed.
      </p>
      <div className="gp-scroll">
        {list.map((i) => (
          <div className="row gp-item" key={i.email}>
            <div>
              <b>{i.email}</b>
              <code>{i.token}</code>
            </div>
            <button
              type="button"
              className="outline"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(i.token)
                  setCopied(i.email)
                } catch {
                  setCopied('manual')
                }
              }}
            >
              {copied === i.email ? 'Copied' : copied === 'manual' ? 'Select code to copy' : 'Copy code'}
            </button>
          </div>
        ))}
      </div>
    </section>
  )
}

export function Group({ go }: { go: Go }) {
  const [data, setData] = useState<Session>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [invites, setInvites] = useState<Invite[]>([])
  async function refresh() {
    try {
      const next = await api<Session>('session')
      if (data?.user?.id !== next.user?.id) {
        setInvites([])
        setNotice('')
      }
      setData(next)
    } catch (e) {
      setError((e as Error).message)
    }
  }
  useEffect(() => {
    void refresh()
    const channel = new BroadcastChannel('claimdesk-group-session')
    channel.onmessage = () => window.location.reload()
    return () => channel.close()
  }, [])
  const act: Action = async (path, body, success, failure) => {
    if (busy) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const response = await api<ResponseData>(path, body, data?.user?.id)
      if (['setup', 'login', 'activate', 'logout'].includes(path)) {
        const channel = new BroadcastChannel('claimdesk-group-session')
        channel.postMessage('changed')
        channel.close()
      }
      if (path === 'logout') {
        window.location.reload()
        return
      }
      if (path !== 'roster') await refresh()
      if (response.invites?.length) setInvites(response.invites)
      setNotice(
        (
          {
            dependents: 'Dependent enrolled.',
            reply: 'Your response is available to the employee.',
            disable: 'Employee access disabled.',
          } as Record<string, string>
        )[path] || '',
      )
      success?.(response)
      if (path !== 'roster') window.scrollTo(0, 0)
    } catch (e) {
      if (failure) failure((e as Error).message)
      else {
        setError((e as Error).message)
        window.scrollTo(0, 0)
      }
    } finally {
      setBusy(false)
    }
  }
  const u = data?.user
  return (
    <section className={'gc gp stack' + (u?.role === 'employee' ? ' gp-member' : '')}>
      {u && (
        <div className="gc-head">
          <div>
            <span className="sp-eyebrow">
              <ClipboardList size={16} /> Group insurance
            </span>
            <h1>
              {
                {
                  insurer: 'Insurance operations',
                  hr: 'Company enrollment',
                  employee: 'My workplace cover',
                }[u.role]
              }
            </h1>
            <p>
              {u.name} · {u.email}
            </p>
          </div>
          <div className="inline">
            <button
              className="outline"
              disabled={busy}
              onClick={() => {
                setError('')
                setNotice('')
                void refresh()
              }}
            >
              <RefreshCw size={16} />
              Refresh
            </button>
            <button className="outline" disabled={busy} onClick={() => act('logout', {})}>
              <LogOut size={16} /> Sign out
            </button>
          </div>
        </div>
      )}
      {error && (
        <div className="alert" role="alert">
          {error} {!data && <button onClick={() => window.location.reload()}>Retry</button>}
        </div>
      )}
      {notice && (
        <div role="status" className="gp-success inline">
          <Check size={17} />
          {notice}
        </div>
      )}
      {invites.length > 0 && <Invitations list={invites} close={() => setInvites([])} />}
      {!data && !error && <p>Opening group insurance…</p>}
      {data && (
        <fieldset disabled={busy} key={u?.id || 'access'}>
          {!u ? (
            <Access setup={data.setup} act={act} go={go} />
          ) : u.role === 'insurer' ? (
            <Operations data={data} act={act} go={go} />
          ) : u.role === 'hr' ? (
            <HR data={data} act={act} />
          ) : (
            <Employee data={data} onReview={refresh} />
          )}
        </fieldset>
      )}
      <small className="gp-disclosure">
        Independent local prototype · No live insurer account or claim submission. Use non-identifying
        records for testing.
      </small>
    </section>
  )
}
