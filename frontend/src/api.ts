export const labels = { eligible: 'Eligible amount', primary: 'Primary paid', secondary: 'Secondary normal' }

export type Analysis = {
  mode: 'local'
  focus: 'patient' | 'primary' | 'secondary' | 'split' | 'unsupported'
  ledger: {
    eligible_paise: number
    primary_paid_paise: number
    secondary_normal_paise: number
    secondary_paid_paise: number
    patient_paise: number
  }
  balance_paise: number
  evidence: {
    document: number | null
    page: number | null
    method: 'PDF text' | 'OCR' | 'Manual'
    field: keyof typeof labels
    line: string
    paise: number
  }[]
}

export type Report = { result: Analysis, question: string, source: string, names: string[] }

export async function analyze(data: FormData, files: File[], sample?: string): Promise<Analysis> {
  const signal = AbortSignal.timeout(35000)
  if (sample) {
    const pdf = await fetch('/samples/' + sample + '.pdf', { signal })
    if (!pdf.ok) throw new Error('Could not load the sample. Try again.')
    data.append('documents', await pdf.blob(), sample + '.pdf')
  } else {
    for (const file of files) data.append('documents', file)
  }
  const res = await fetch('/api/analyze', { method: 'POST', body: data, signal })
  if (!res.ok) {
    const error = await res.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : 'Analysis failed. Check the local server and retry.')
  }
  const result = await res.json()
  if (result?.mode !== 'local' || !result.ledger || !Array.isArray(result.evidence)) {
    throw new Error('Unexpected response from the local server.')
  }
  return result
}
