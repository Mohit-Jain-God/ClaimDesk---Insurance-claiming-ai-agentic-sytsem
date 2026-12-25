import { ArrowLeft, ChevronRight, CircleCheck, ClipboardList } from 'lucide-react'
import { labels, type Report } from './api'

const indian = new Intl.NumberFormat('en-IN')
function inr(paise: number) {
  const digits = String(paise).padStart(3,'0')
  const fraction = digits.slice(-2)
  return '₹' + indian.format(BigInt(digits.slice(0,-2))) + (fraction === '00' ? '' : '.' + fraction)
}

export function Dashboard({ report, reset }: { report: Report, reset: () => void }) {
  const { result, names, source, question } = report
  const { ledger, balance_paise, evidence, focus } = result
  const { eligible_paise: total, primary_paid_paise: primary, secondary_normal_paise: normal,
    secondary_paid_paise: secondary, patient_paise: patient } = ledger
  const parts = [
    { label: 'Primary plan', amount: primary, color: '#4f56de' },
    { label: 'Secondary plan', amount: secondary, color: '#0ba898' },
    { label: 'Your share', amount: patient, color: '#e89a3b' },
  ]
  const answers = {
    patient: 'Your estimated share is ' + inr(patient) + '.',
    primary: 'The primary plan contributes ' + inr(primary) + '.',
    secondary: 'The secondary plan contributes ' + inr(secondary) + '.',
    split: 'After both plans contribute, your share is ' + inr(patient) + '.',
    unsupported: 'This demo only explains the cost split. It cannot verify coverage or approve a claim.',
  }
  return <section className="results">
    <button className="back" onClick={reset}><ArrowLeft size={17}/>Back home</button>
    <div className="row title">
      <div><h1 tabIndex={-1}>Your cost breakdown</h1><p>{source} · Simulated estimate</p></div>
      <button className="primary" onClick={reset}>Start new analysis</button>
    </div>
    <div className="layout">
      <section className="card costs">
        <div className="row"><h2>Eligible bill</h2><h2>{inr(total)}</h2></div>
        <div className="bar" aria-hidden="true">
          {parts.map(p => <span key={p.label} style={{ flexGrow: p.amount, background: p.color }}/>)}
        </div>
        {parts.map(p => <div key={p.label} className="row part">
          <i style={{background: p.color}}/>{p.label}<b>{inr(p.amount)}</b>
        </div>)}
        <div className="verified"><CircleCheck size={17}/>All amounts reconcile to the eligible bill</div>
        <details>
          <summary><ChevronRight size={16}/>How we calculated this</summary>
          <p>After the primary payment, {inr(total)} − {inr(primary)} leaves {inr(balance_paise)}.</p>
          <p>The second plan’s normal benefit is {inr(normal)} on the original bill. The assessment uses the smaller of that benefit and the remaining balance, so this plan pays {inr(secondary)}.</p>
          <p>Your share is {inr(balance_paise)} − {inr(secondary)} = {inr(patient)}. No additional deductible is applied.</p>
        </details>
      </section>
      <aside>
        <section className="card answer">
          <h2>Your question</h2><p>{question}</p><strong>{answers[focus]}</strong>
        </section>
        <section className="card sources">
          <h2><ClipboardList size={19}/>Source amounts</h2>
          {evidence.some(e => e.method === 'OCR') && <p className="notice">Check each scanned figure against the original. OCR can misread digits.</p>}
          {evidence.map(e => <div key={e.field}>
            <div className="row">{labels[e.field]}<b>{inr(e.paise)}</b></div>
            <small>{e.document && names[e.document - 1] + ' · Page ' + e.page + ' · '}{e.method}</small>
          </div>)}
        </section>
      </aside>
    </div>
    <p className="note">Local calculation using supplied benefits. Eligibility and policy terms have not been verified.</p>
  </section>
}
