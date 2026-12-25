import { useRef, useState, type FormEvent } from 'react'
import { ArrowRight, Check, ChevronRight, CircleAlert, CloudUpload, FileText,
  FlaskConical, Hospital, LoaderCircle, LockKeyhole, Stethoscope, X } from 'lucide-react'
import { analyze, labels, type Report } from './api'

const cases = [
  { id: 'hospital', name: 'Hospital stay', hint: 'Two plans with a balance', Icon: Hospital, question: 'How much will I pay out of pocket?' },
  { id: 'surgery', name: 'Day surgery', hint: 'Overlapping benefits', Icon: Stethoscope, question: 'How much does my secondary plan pay?' },
  { id: 'diagnostics', name: 'Diagnostic tests', hint: 'Amounts with paise', Icon: FlaskConical, question: 'How is the bill split between both plans and me?' },
]

export function Home({ complete, showHelp }: { complete: (report: Report) => void, showHelp: () => void }) {
  const [sample, setSample] = useState<typeof cases[number]>()
  const [files, setFiles] = useState<File[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)
  const picker = useRef<HTMLInputElement>(null)
  const manual = useRef<HTMLDetailsElement>(null)
  const form = useRef<HTMLFormElement>(null)
  const alert = useRef<HTMLDivElement>(null)

  function choose(item?: typeof cases[number]) {
    if (busy) return
    setError('')
    setSample(item)
    setFiles([])
    setQuestion(item?.question ?? '')
    if (item) form.current?.scrollIntoView({ block: 'nearest' })
  }

  function fail(message: string) {
    setError(message)
    requestAnimationFrame(() => alert.current?.scrollIntoView({ block: 'nearest' }))
  }

  function addFiles(incoming: FileList | null) {
    if (!incoming?.length || busy) return
    const next = [...files, ...incoming]
    setError('')
    if (next.length > 3 || next.some(f => f.size > 5 * 1024 * 1024 || !f.size ||
        !['application/pdf','image/jpeg','image/png'].includes(f.type))) {
      setFiles([])
      return fail('Selection cleared. Choose up to three non-empty PDF, PNG or JPEG files of 5 MB each.')
    }
    setFiles(next)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    const data = new FormData(event.currentTarget)
    if (!sample && !files.length && !Object.keys(labels).some(key => data.get(key))) {
      return fail('Upload a document, choose a sample or enter amounts manually.')
    }
    if (!question.trim()) return fail('Enter a question about your costs.')
    setBusy(true)
    try {
      const result = await analyze(data, files, sample?.id)
      complete({ result, question, source: sample ? 'Sample · ' + sample.name :
        files.length ? 'Uploaded documents' : 'Manual entry',
        names: sample ? [sample.name + '.pdf'] : files.map(f => f.name) })
    } catch (e) {
      const message = e instanceof TypeError ? 'Cannot reach ClaimDesk. Check your local server and retry.' :
        e instanceof Error ? e.message : 'Could not complete the analysis.'
      if (message.includes('missing amounts') && manual.current) manual.current.open = true
      fail(message)
    } finally {
      setBusy(false)
    }
  }

  return <>
    <section className="intro">
      <div>
        <h1 tabIndex={-1}>Know your share of the bill<span>.</span></h1>
        <p>See how two insurance plans split your medical costs and what you may owe.</p>
      </div>
      <img alt="" src="/illustration.svg"/>
    </section>
    <div className="layout">
      <form ref={form} className="card entry" onSubmit={submit} aria-busy={busy}>
        <fieldset disabled={busy}>
          <h2>New analysis</h2>
          <div className="row">
            <strong>Medical documents</strong>
            {sample ? <button type="button" className="link" onClick={() => choose()}>Use my files</button> :
              <small>Fictional data only</small>}
          </div>
          {sample ? <div className="selected">
            <FileText/><div><b>{sample.name}</b><small>Sample document · PDF</small></div>
            <a href={'/samples/' + sample.id + '.pdf'} download>Download</a>
          </div> : <>
            <input type="file" multiple hidden ref={picker} accept=".pdf,.jpg,.jpeg,.png"
              onChange={e => { addFiles(e.target.files); e.target.value = '' }}/>
            <button type="button" className={'drop' + (drag ? ' drag' : '')}
              onClick={() => picker.current?.click()}
              onDragOver={e => { e.preventDefault(); setDrag(true) }}
              onDragLeave={() => setDrag(false)}
              onDrop={e => { e.preventDefault(); setDrag(false); addFiles(e.dataTransfer.files) }}>
              <CloudUpload size={32} strokeWidth={1.8}/>
              <span>Drop files here or <b>browse files</b></span>
              <small>PDF, JPG or PNG · Up to 3 files, 5 MB each</small>
            </button>
            {files.map((file,i) => <div className="selected" key={i}>
              <FileText/><div>{file.name}</div>
              <button type="button" aria-label={'Remove ' + file.name}
                onClick={() => { setFiles(files.filter((_,j) => j !== i)); setError('') }}><X size={18}/></button>
            </div>)}
            <button type="button" className="format" onClick={showHelp}>File format</button>
            <details ref={manual}>
              <summary><ChevronRight size={16}/>Enter amounts manually</summary>
              <p>Fill only the amounts missing from your documents. Use the second plan’s normal benefit on the original bill.</p>
              <div className="amounts">{Object.entries(labels).map(([key, label]) =>
                <label key={key}>{label} <input name={key} inputMode="decimal" maxLength={32} placeholder="₹ 0.00"/></label>)}</div>
            </details>
          </>}
          <label htmlFor="question">Your question</label>
          <textarea id="question" name="question" value={question} maxLength={500} rows={2}
            onChange={e => setQuestion(e.target.value)} placeholder="How much will I pay out of pocket?"/>
          {error && <div className="alert" role="alert" ref={alert}><CircleAlert size={18}/>{error}</div>}
          <button className="primary" type="submit">
            {busy ? <><LoaderCircle className="spin" size={20}/>Analyzing your estimate…</> :
              <>Start new analysis <ArrowRight size={19}/></>}
          </button>
        </fieldset>
      </form>
      <aside>
        <section className="card samples">
          <h2>Try a sample case</h2>
          <p>Explore a fictional bill and two plan benefits.</p>
          {cases.map((item) =>
            <button className="case" key={item.id} aria-pressed={sample?.id === item.id} disabled={busy}
              onClick={() => choose(item)}>
              <span className={'tile ' + item.id}><item.Icon size={22}/></span>
              <span><b>{item.name}</b><small>{item.hint}</small></span>
              {sample?.id === item.id ? <Check size={18}/> : <ChevronRight size={18}/>}
            </button>)}
        </section>
        <section className="privacy">
          <LockKeyhole size={20}/>
          <div><h3>Private by design</h3>
          <p>Use fictional documents only. Files stay on this device. Local rules calculate your estimate without a live AI model.</p></div>
        </section>
      </aside>
    </div>
  </>
}
