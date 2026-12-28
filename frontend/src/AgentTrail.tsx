import { useState } from 'react'
import {
  Workflow,
  ScanText,
  ClipboardList,
  Landmark,
  Calculator,
  ShieldCheck,
  Send,
  Check,
  Play,
  CircleAlert,
  Minus,
} from 'lucide-react'
import './agentTrail.css'

const team = [
  [
    'supervisor',
    'Supervisor',
    Workflow,
    'Reads the question and chooses the evidence checks this case needs.',
  ],
  [
    'documents',
    'Documents',
    ScanText,
    'Reads uploaded bills and reports, then checks names, treatment dates and amounts for conflicts.',
  ],
  [
    'coding',
    'Medical coding',
    ClipboardList,
    'Looks for codes printed in the clinical records. It never invents a code or uses one to set a payout.',
  ],
  [
    'insurance',
    'Insurance',
    Landmark,
    'Searches the selected policy editions or checks the sample insurer schedules. Can run alongside medical coding.',
  ],
  [
    'coordinate',
    'Benefits',
    Calculator,
    'Calculates the contributions in payment order and limits the second payment to the unpaid eligible balance.',
  ],
  [
    'critic',
    'Independent check',
    ShieldCheck,
    'Rechecks the figures against source amounts and blocks the report if the split does not balance.',
  ],
  [
    'communicate',
    'Communication',
    Send,
    'Turns the verified findings into a report, an audio summary when costs are known and draft letters when supported.',
  ],
] as const
export type AgentEvent = {
  role: string
  status: 'running' | 'done' | 'blocked' | 'skipped'
  summary?: string
  ms?: number
}
export type Code = { document: number; page: number; value: string; method: string }

export async function runAgents<T>(body: FormData, onEvent: (e: AgentEvent) => void): Promise<T> {
  const response = await fetch('/api/records/check', {
    method: 'POST',
    body,
    headers: { Accept: 'application/x-ndjson' },
  })
  if (!response.ok || !response.body) {
    const data = await response.json().catch(() => null)
    throw Error(typeof data?.detail === 'string' ? data.detail : 'Check the details and try again.')
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let pending = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      pending += value
      const lines = pending.split('\n')
      pending = lines.pop()!
      for (const line of lines) {
        if (!line) continue
        const e = JSON.parse(line)
        if (e.type === 'error') throw Error(e.detail)
        if (e.type === 'agent') onEvent(e)
        if (e.type === 'result') return e.result
      }
    }
    throw Error('The check stopped before a report was ready. Please retry.')
  } finally {
    reader.releaseLock()
  }
}

export function AgentTrail({
  events = [],
  codes = [],
  running = false,
  example,
  failed = false,
}: {
  events?: AgentEvent[]
  codes?: Code[]
  running?: boolean
  example?: () => void
  failed?: boolean
}) {
  const [focus, setFocus] = useState<string>()
  const map = new Map(events.map((e) => [e.role, e]))
  const done = Array.from(map.values()).filter((e) => e.status === 'done').length
  const active = Array.from(map.values())
    .reverse()
    .find((e) => e.status === 'blocked' || (!failed && e.status === 'running'))
  const preview = !!example
  const selected =
    team.find(([id]) => id === (running || failed ? active?.role : focus)) ??
    team.find(([id]) => id === focus) ??
    team[0]
  const current = map.get(selected[0])
  const title = preview
    ? 'How 7 agents check a case'
    : running
      ? 'Checking your case…'
      : failed
        ? 'Check paused'
        : done + ' of 7 agents ran'
  return (
    <section className={'ag-team' + (preview ? ' ag-preview' : '')} aria-label="Coverage agents">
      <div className="ag-top">
        <div>
          <h2>{title}</h2>
          <p>
            {preview
              ? 'Explore each role or run a fictional knee surgery case with two plans.'
              : running
                ? 'Local processing · Updates come from the running workflow.'
                : failed
                  ? 'No result released. Review the details below.'
                  : 'Local workflow · Select a role to see its findings and timing.'}
          </p>
        </div>
        {example && (
          <button type="button" className="ag-demo" onClick={example}>
            <Play size={16} />
            Run sample case
          </button>
        )}
      </div>
      <div className="ag-roles">
        {team.map(([id, name, Icon]) => {
          const event = map.get(id)
          const status = event?.status
          const Tag =
            status === 'done'
              ? Check
              : status === 'blocked'
                ? CircleAlert
                : status === 'skipped'
                  ? Minus
                  : null
          return (
            <button
              type="button"
              key={id}
              aria-pressed={selected[0] === id}
              className={'ag-role ' + (status || '')}
              onClick={() => setFocus(id)}
            >
              <span>
                <Icon size={20} />
                {Tag && (
                  <em>
                    <Tag size={12} />
                  </em>
                )}
              </span>
              <b>{name}</b>
              {!preview && (
                <small>
                  {status === 'done'
                    ? 'Complete'
                    : status === 'skipped'
                      ? 'Skipped'
                      : status === 'blocked'
                        ? 'Stopped'
                        : status === 'running' && !failed
                          ? 'Running'
                          : failed
                            ? 'Not run'
                            : 'Waiting'}
                </small>
              )}
            </button>
          )
        })}
      </div>
      <div className="ag-finding" aria-live="polite">
        <strong>{selected[1]}</strong>
        <span>{current?.summary || selected[3]}</span>
        {current?.ms !== undefined && <small>{current.ms} ms</small>}
      </div>
      {selected[0] === 'coding' &&
        codes.map((c, i) => (
          <p key={i}>
            Document {c.document} · Page {c.page} · {c.method} · {c.value}
          </p>
        ))}
    </section>
  )
}
