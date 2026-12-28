import { createContext, useContext } from 'react'

export type Entry = {
  member_id: string
  treatment: string
  service_date: string | null
  schedule: string
  bill?: { gross: number } | null
}
export type ActivityEvent = {
  agent: string
  tool: string
  revision: number
  status: string
  started: string
  duration_ms?: number
  retry?: number
  failure?: string
  evidence?: string
  decision?: string
  mode?: string
}
type Plan = {
  member_id: string
  provider: string
  policy_id: string
  relationship: string
  limit: number
  used: number
  coinsurance_bps: number
  sublimit: number
  deductible: number
  deductible_used: number
  copay: number
  oop: number | null
}
export type Detail = {
  terms: Plan
  deductible_before: number
  deductible_applied: number
  deductible_after: number
  copayment: number
  coinsurance: number
  oop_relief: number
  normal: number
  remaining_cover: number
}
export type Ledger = {
  bill: { gross: number; advance: number; excluded: number; nonpayable: number; adjustment: number }
  eligible: number
  first: Detail
  second: Detail
  primary: number
  balance: number
  secondary: number
  patient: number
}
export type Totals = {
  gross: number
  eligible: number
  primary: number
  secondary: number
  patient: number
  insured: number
  coverage: string
  providers: Record<string, number>
  eligible_patient: number[]
}
export type Edition = { id: string; title: string; version: string; insurer: string; product: string }
export type Clauses = {
  metadata: Edition
  evidence: { document: string; page: number; quote: string; clause: string }[]
}
export type Message = {
  question: string
  answer: string
  revision: number
  mode: string
  link?: string
  totals?: Totals
  clauses?: Clauses
}
export type HistoryItem = {
  case_id: string
  title: string
  status: string
  updated: string
  created: string
  sample: boolean
  members?: string[]
  totals?: Totals
  pending?: string
  documents: number
  artifacts: string[]
}
export type Snapshot = {
  case_id: string
  title: string
  status: string
  revision: number
  events: ActivityEvent[]
  plan?: { actions: string[]; intents: string[]; reason: string }
  request: { question: string; edition: string; entries: Entry[]; sample?: boolean; mode: string }
  findings?: { field: string; reason: string; document?: number; evidence: string[] }[]
  corrections?: { revision: number; source: string; fields: string[]; replaced_documents: boolean }[]
  records?: {
    kind: string
    fields: {
      field: string
      value: string
      page: number
      method: string
      quote: string
      paise: number | null
    }[]
  }[]
  resolved: Entry[]
  sources: {
    patient: string
    source: string
    issuer: string
    status: string
    waiting_days: number
    exclusion: string
    terms: Plan
  }[][]
  document_groups?: number[][]
  draft_options?: {
    member: string
    patient: string
    documents: number[]
    needed: string[]
    reimbursement: boolean
  }[]
  codes?: {
    code: string
    source: string
    system: string
    version: string
    quote: string
    document: number
    page: number
    caution?: string
  }[]
  clauses?: Clauses
  labels: Record<string, string>
  output?: {
    ledgers: Ledger[]
    explanations: string[]
    drafts: string[]
    orders: { primary: string; secondary: string; reason: string; rule: string }[]
    missing: string[]
  }
  messages: Message[]
  totals?: Totals
  scenario?: {
    ledgers: Ledger[]
    totals: Totals
    change: Record<string, string | number | boolean>
    difference: number
    explanation: string
  }
  needed: string[]
  letters: boolean
  reimbursement: boolean
}
export type Send = (text: string, params?: Record<string, unknown>) => Promise<boolean>
export type Navigate = (where: string) => void
export const money = (n: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: n % 100 ? 2 : 0,
  }).format(n / 100)
export const format = (text: string) => text.toLowerCase().replaceAll('_', ' ')
export const base = '/api/cases'
export const url = (id: string) => base + '/' + id
export const fresh = 'How much will I pay across both plans?'
export const Workspace = createContext<{ go: Navigate; editions: Edition[]; enabled: boolean }>({
  go: () => {},
  editions: [],
  enabled: false,
})
export const useDesk = () => useContext(Workspace)
export function paise(value: string) {
  if (!/^\d{1,12}(\.\d{1,2})?$/.test(value))
    throw Error('Use nonnegative INR amounts with up to two decimal places.')
  const [rupees, rest = ''] = value.split('.')
  return Number(rupees + rest.padEnd(2, '0'))
}
export const post = (body: unknown) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let r: Response
  try {
    r = await fetch(path, { signal: AbortSignal.timeout(120000), ...init })
  } catch {
    throw Error("Can't reach ClaimDesk. Check the local server and retry.")
  }
  if (!r.ok) {
    const err = await r.json().catch(() => ({}))
    throw Error(typeof err.detail === 'string' ? err.detail : 'Check the input and try again.')
  }
  return r.json()
}
export function submitCase(
  data: FormData,
  id: string,
  progress: (n: number) => void,
  signal: AbortSignal,
) {
  return new Promise<void>((resolve, reject) => {
    const req = new XMLHttpRequest()
    req.open('POST', url(id))
    req.timeout = 120000
    req.upload.onprogress = (e) => {
      if (e.lengthComputable) progress(Math.round((e.loaded * 100) / e.total))
    }
    req.onerror = req.ontimeout = () =>
      reject(Error("Can't reach ClaimDesk. Check your server, then check history before retrying."))
    req.onabort = () => reject(Error('Upload interrupted. Check My Analyses.'))
    req.onload = () => {
      if (req.status === 202) return resolve()
      let message = 'Check your files and question.'
      try {
        const error = JSON.parse(req.responseText)
        if (typeof error.detail === 'string') message = error.detail
      } catch {}
      reject(Error(message))
    }
    signal.addEventListener('abort', () => req.abort(), { once: true })
    req.send(data)
  })
}
