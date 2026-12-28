import { useState, useEffect, useRef } from 'react'

import {
  CircleHelp,
  X,
  House,
  MessagesSquare,
  FolderOpen,
  Files,
  Settings,
  Menu,
  Plus,
  ShieldCheck,
  ArrowUpRight,
  ChevronRight,
  History as Clock,
} from 'lucide-react'
import '@fontsource-variable/inter'
import { Home } from './Home'
import { Metrics, Sankey } from './Financial'
import type { Snapshot } from './caseApi'
import { Dashboard } from './Dashboard'
import { Intelligence } from './Intelligence'
import { Coordination } from './Coordination'
import type { Report } from './api'
import {
  Workspace,
  useDesk,
  api,
  base,
  url,
  post,
  money,
  format,
  type HistoryItem,
  type Edition,
} from './caseApi'
import './styles.css'
import './workspace.css'

const routes = [
  ['home', 'Home', House],
  ['assistant', 'AI Assistant', MessagesSquare],
  ['history', 'My Analyses', FolderOpen],
  ['documents', 'Documents', Files],
  ['settings', 'Settings', Settings],
] as const
export function App() {
  const [route, setRoute] = useState(location.hash.slice(1) || 'home')
  const [report, setReport] = useState<Report>()
  const [drawer, setDrawer] = useState(false)
  const [enabled, setEnabled] = useState(false)
  const [editions, setEditions] = useState<Edition[]>([])
  const [offline, setOffline] = useState(false)
  const help = useRef<HTMLDialogElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const [page, id, section] = route.split('/')
  useEffect(() => {
    const change = () => {
      setDrawer(false)
      setRoute(location.hash.slice(1) || 'home')
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    let stale = false
    const load = async () => {
      try {
        const [status, list] = await Promise.all([
          api<{ live_configured: boolean }>('/api/intelligence/status'),
          api<Edition[]>('/api/intelligence/policies'),
        ])
        if (!stale) {
          setEnabled(status.live_configured)
          setEditions(list)
          setOffline(false)
        }
      } catch {
        if (!stale) setOffline(true)
      }
    }
    load()
    return () => {
      stale = true
    }
  }, [page])
  useEffect(() => {
    if (drawer) dialog.current?.showModal()
    else dialog.current?.close()
  }, [drawer])
  const go = (next: string) => {
    setDrawer(false)
    if (next !== 'estimate') setReport(undefined)
    location.hash = next
  }
  const complete = (value: Report) => {
    setReport(value)
    go('estimate')
  }
  const title =
    routes.find((x) => x[0] === page)?.[1] ||
    (
      {
        case: 'Analysis',
        coordination: 'New analysis',
        estimate: 'Cost breakdown',
        tools: 'Policy workspace',
      } as Record<string, string>
    )[page] ||
    'Home'
  const menu = (
    <>
      <button className="brand" onClick={() => go('home')}>
        <img src="/mark.svg" alt="" width="31" />
        ClaimDesk
      </button>
      <button className="primary" onClick={() => go('coordination/' + crypto.randomUUID())}>
        <Plus size={19} />
        New analysis
      </button>
      <nav aria-label="Main">
        {routes.map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => go(key === 'assistant' && page === 'case' ? 'case/' + id + '/chat' : key)}
            aria-current={
              page === key || (page === 'case' && section === 'chat' && key === 'assistant')
                ? 'page'
                : undefined
            }
          >
            <Icon size={19} />
            {label}
          </button>
        ))}
      </nav>
      <div className="safe">
        <ShieldCheck size={22} />
        <b>Local workspace</b>
        <small>For fictional records. No claims are submitted.</small>
      </div>
    </>
  )
  return (
    <Workspace.Provider value={{ go, enabled, editions }}>
      <div className="shell">
        <div className="rail">{menu}</div>
        <dialog className="drawer" ref={dialog} onClose={() => setDrawer(false)}>
          <button aria-label="Close navigation" onClick={() => setDrawer(false)}>
            <X />
          </button>
          {menu}
        </dialog>
        <div className="canvas">
          <header>
            <div className="top">
              <button
                className="hamburger"
                aria-label="Open navigation"
                aria-expanded={drawer}
                onClick={() => setDrawer(true)}
              >
                <Menu />
              </button>
              <b>{title}</b>
              {page === 'case' && <small> / {id?.slice(0, 8)}</small>}
              <span className="mode">
                <i />
                {offline ? 'Offline' : 'Local mode'}
              </span>
              <button
                className="help"
                onClick={() => help.current?.showModal()}
                aria-label="How it works"
              >
                <CircleHelp size={18} />
                <span>How it works</span>
              </button>
            </div>
          </header>
          <main key={page === 'case' ? id : route} className="work">
            {offline && (
              <div className="alert" role="alert">
                Server unavailable. Check the local service.
                <button onClick={() => location.reload()}>Retry</button>
              </div>
            )}
            {page === 'estimate' && report ? (
              <Dashboard
                report={report}
                reset={() => {
                  setReport(undefined)
                  go('home')
                }}
              />
            ) : page === 'tools' ? (
              <Intelligence back={() => go('home')} />
            ) : page === 'history' || page === 'documents' ? (
              <History documents={page === 'documents'} />
            ) : page === 'settings' ? (
              <Preferences />
            ) : page === 'case' && id ? (
              <Coordination id={id} section={section} complete={complete} />
            ) : (
              <>
                <Home mode={page} complete={complete} showHelp={() => help.current?.showModal()} />
                {page === 'home' && <History compact />}
              </>
            )}
          </main>
        </div>
      </div>
      <dialog ref={help} aria-labelledby="help-title">
        <div className="row">
          <h2 id="help-title">How it works</h2>
          <button aria-label="Close" onClick={() => help.current?.close()}>
            <X />
          </button>
        </div>
        <p>
          Ask a question or upload labelled fictional records. For a campus estimate include Member ID,
          Treatment and Invoice total. Try M103 with MRI, or open the Sen household sample.
        </p>
        <p>
          For a quick estimate with known plan benefits, enter the amounts manually or supply a statement
          with these labels.
        </p>
        <pre>{'Eligible amount: INR 12000\nPrimary paid: INR 6000\nSecondary normal: INR 4500'}</pre>
        <p>
          Secondary normal is the independent benefit on the whole eligible bill. Each input is used
          once. Verify all scans. Quick estimates are temporary. Saved case records stay on this device.
        </p>
        <a href="/samples/hospital.pdf" download>
          Download an example PDF
        </a>
      </dialog>
    </Workspace.Provider>
  )
}
function Preferences() {
  const { enabled } = useDesk()
  const [language, setLanguage] = useState(localStorage.getItem('speech') || 'en')
  return (
    <div className="stack">
      <h1>Settings</h1>
      <section className="card stack">
        <h2>Audio summaries</h2>
        <label>
          Preferred language
          <select
            value={language}
            onChange={(e) => {
              localStorage.setItem('speech', e.target.value)
              setLanguage(e.target.value)
            }}
          >
            <option value="en">English</option>
            <option value="hi">Hindi</option>
            <option value="mr">Marathi</option>
          </select>
        </label>
        <h2>Processing and storage</h2>
        <p>
          Local processing is the default. Gemini is{' '}
          {enabled ? 'configured and requires consent for each request' : 'unavailable on this server'}.
          Charges may apply for live use.
        </p>
        <p>
          Anyone using this local workspace can reopen saved cases, questions and attachments. Use only
          fictional records. No insurer receives a submission.
        </p>
      </section>
    </div>
  )
}
function History({ compact = false, documents = false }: { compact?: boolean; documents?: boolean }) {
  const { go } = useDesk()
  const [items, setItems] = useState<HistoryItem[]>()
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [editing, setEditing] = useState('')
  const [name, setName] = useState('')
  const [load, setLoad] = useState(0)
  useEffect(() => {
    let current = true
    api<HistoryItem[]>(base)
      .then((x) => {
        if (current) setItems(x)
      })
      .catch((e) => {
        if (current) setError(e.message)
      })
    return () => {
      current = false
    }
  }, [load])
  const visible = items
    ?.filter(
      (x) =>
        (!documents || x.documents || x.totals) &&
        (!status || x.status === status) &&
        [x.title, x.case_id, ...(x.members || [])]
          .join(' ')
          .toLowerCase()
          .includes(search.toLowerCase()),
    )
    .slice(0, compact ? 3 : undefined)
  const date = (value: string) =>
    value
      ? new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
      : 'Unknown date'
  return (
    <section className={'stack records ' + (compact ? 'recent' : '')}>
      <div className="row">
        {compact ? <h2>Recent analyses</h2> : <h1>{documents ? 'Documents' : 'My Analyses'}</h1>}
        {compact ? (
          <button className="link" onClick={() => go('history')}>
            View all <ChevronRight size={16} />
          </button>
        ) : (
          <button className="primary" onClick={() => go(documents ? 'tools' : 'coordination')}>
            {documents ? 'Inspect documents & policies' : 'Start new analysis'}
          </button>
        )}
      </div>
      {!compact && (
        <div className="pair">
          <input
            placeholder="Search by title, patient or reference"
            aria-label="Search analyses"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select
            aria-label="Filter by status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {[...new Set(items?.map((x) => x.status))].map((s) => (
              <option key={s} value={s}>
                {format(s)}
              </option>
            ))}
          </select>
        </div>
      )}
      {error ? (
        <div role="alert" className="alert">
          {error}
          <button
            onClick={() => {
              setError('')
              setLoad((n) => n + 1)
            }}
          >
            Retry
          </button>
        </div>
      ) : !items ? (
        <p role="status">Loading history…</p>
      ) : (
        <div className="card list">
          {!visible?.length && (
            <div className="inline">
              <Clock size={19} />
              <p>
                {status || search
                  ? 'No matching analyses.'
                  : 'Saved analyses will appear here. Start with a question or a fictional bill.'}
              </p>
            </div>
          )}
          {visible?.map((x) => (
            <article key={x.case_id}>
              <div className="row">
                <button
                  className="openCase"
                  onClick={() => go('case/' + x.case_id + (documents ? '/evidence' : ''))}
                >
                  <span>
                    {x.title}
                    <small>
                      {x.sample ? 'Sample · ' : ''}
                      {date(x.updated)} · {x.case_id.slice(0, 8)}
                    </small>
                  </span>
                  <ArrowUpRight size={16} />
                </button>
                <span className="badge">{format(x.status)}</span>
              </div>
              {!compact && (
                <>
                  <small>
                    Created {date(x.created)} · {x.members?.join(', ')} · {x.documents || 0} uploads
                  </small>
                  {x.totals && (
                    <p>
                      Submitted {money(x.totals.gross)} · Your estimate {money(x.totals.patient)}
                    </p>
                  )}
                  {x.pending && <p>{x.pending}</p>}
                  <div className="inline">
                    {x.totals && (
                      <button className="link" onClick={() => go('case/' + x.case_id + '/outputs')}>
                        View outputs {x.artifacts.length ? '· ' + x.artifacts.join(', ') : ''}
                      </button>
                    )}
                    <button
                      className="link"
                      onClick={() => {
                        setEditing(x.case_id)
                        setName(x.title)
                      }}
                    >
                      Rename
                    </button>
                  </div>
                  {editing === x.case_id && (
                    <form
                      className="inline"
                      onSubmit={async (e) => {
                        e.preventDefault()
                        try {
                          const v = await api<{ revision: number }>(url(x.case_id))
                          await api(
                            url(x.case_id) + '/metadata',
                            post({ title: name, revision: v.revision }),
                          )
                          setEditing('')
                          setLoad((n) => n + 1)
                        } catch (e) {
                          setError((e as Error).message)
                        }
                      }}
                    >
                      <input
                        aria-label="Analysis title"
                        required
                        maxLength={80}
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                      />
                      <button>Save title</button>
                    </form>
                  )}
                </>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export function PublicDemo() {
  const [example, setExample] = useState<Snapshot>()
  const [error, setError] = useState(false)
  return (
    <main className="stack" style={{ maxWidth: 1100, margin: 'auto', padding: '4vw' }}>
      <small>ClaimDesk · Read-only synthetic demo</small>
      <h1>How do two policies share a family’s bills?</h1>
      <p>
        Explore a fictional physiotherapy invoice and an ACL surgery estimate. Uploads, personal history
        and external models are disabled.
      </p>
      {!example && (
        <button
          className="primary"
          onClick={async () => {
            try {
              setExample(await api<Snapshot>('/api/demo'))
            } catch {
              setError(true)
            }
          }}
        >
          Show family estimate
        </button>
      )}
      {error && !example && <p role="alert">Example unavailable. Please retry.</p>}
      {example && (
        <>
          <Metrics t={example.totals!} />
          <Sankey v={example} items={example.output!.ledgers} />
          <section className="card stack">
            <h2>How the simulation works</h2>
            {example.output!.explanations.map((text, i) => (
              <p key={i}>{text}</p>
            ))}
            <small>Fictional campus-v1 terms. No claim has been submitted or approved.</small>
          </section>
        </>
      )}
    </main>
  )
}
