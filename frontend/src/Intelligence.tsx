import { useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, BookOpen, FileSearch, MessageSquare } from 'lucide-react'

type Edition = {id:string; title:string; insurer:string; product:string; version:string; profile:string}
type Fact = {field:string; value:string; page:number; quote:string; method:string}
type RecordData = {document:number; filename:string; kind:string; fields:Fact[]; issues:string[]; pages:string[]; trace:string[]; items:{label:string;quantity:number;quote:string;page:number}[]}
type Output = {mode?:string; records?:RecordData[]; coding_suggestions?:{document:number;page:number;term:string;code:string;system:string;version:string;source:string}[]; review_required?:boolean; intent?:{intents:string[];people:string[];treatments:string[];amounts:string[];clarification:string[];expenses:{person:string|null;treatment:string|null;amount:string;excerpt:string}[]};
  trace?:{mode:string;latency_ms:number};status?:string;conclusion?:string;required_information?:string[];evidence?:{clause:string|null;page:number;document:string;quote:string}[];edition?:string}

async function call(path:string,options?:RequestInit) {
  const r=await fetch('/api/intelligence/'+path,{signal:AbortSignal.timeout(120000),...options})
  if(!r.ok) {
    const err=await r.json().catch(()=>({}))
    throw new Error(typeof err.detail==='string'?err.detail:'Check the input and retry.')
  }
  return r.json()
}
export function Intelligence({back}:{back:()=>void}) {
  const [tab,setTab]=useState('Documents')
  const [result,setResult]=useState<Output>()
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [live,setLive]=useState(false)
  const [enabled,setEnabled]=useState(false)
  const [editions,setEditions]=useState<Edition[]>([])
  const [edition,setEdition]=useState('')
  useEffect(()=>{
    let current=true
    Promise.all([call('status'),call('policies')]).then(([status,list])=>{
      if(current){setEnabled(status.live_configured);setEditions(list);setEdition(list[0]?.id??'')}
    }).catch(()=>{if(current)setError('Cannot reach the intelligence service.')})
    return ()=>{current=false}
  },[])
  function change(value:string) {setTab(value);setResult(undefined);setError('');setLive(false)}
  async function submit(e:FormEvent<HTMLFormElement>,index=false) {
    e.preventDefault()
    setResult(undefined);setError('');setBusy(true)
    const data=new FormData(e.currentTarget)
    try {
      let response
      if(index) {
        response=await call('policies',{method:'POST',body:data})
        const list=await call('policies');setEditions(list);setEdition(response.edition)
      } else if(tab==='Documents') {
        data.set('mode',live?'live':'local');data.set('consent',String(live))
        response=await call('documents',{method:'POST',body:data})
      } else {
        const question=data.get('question')
        response=await call(tab==='Question'?'intent':'policy-answer',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify(tab==='Question'?{question,mode:live?'live':'local',consent:live}:{edition,question,mode:live?'live':'local',consent:live})})
      }
      setResult(response)
    } catch(err) {setError(err instanceof Error?err.message:'Request failed.')}
    finally {setBusy(false);setLive(false)}
  }
  return <section className="intel">
    <button className="back" onClick={back} disabled={busy}><ArrowLeft size={16}/> Back home</button>
    <h1>Document &amp; policy workspace</h1>
    <p>Inspect fictional records, identify missing information and look up the wording in one policy edition.</p>
    <nav aria-label="Workspace tools">{[['Documents',FileSearch],['Question',MessageSquare],['Policies',BookOpen]].map(([name,Icon])=>{
      const Symbol=Icon as typeof BookOpen
      return <button key={String(name)} disabled={busy} aria-pressed={tab===name} onClick={()=>change(String(name))}><Symbol size={17}/>{String(name)}</button>
    })}</nav>
    <section className="card" key={tab}>
      <form onSubmit={submit} onChange={e=>{
        const input=e.nativeEvent.target
        setResult(undefined)
        setError('')
        if(!(input instanceof HTMLInputElement && input.type==='checkbox')) setLive(false)
      }}><fieldset disabled={busy}>
        <h2>{tab==='Documents'?'Inspect documents':tab==='Question'?'Understand a question':'Search policy wording'}</h2>
        {tab==='Documents'?<label>Fictional records<input name="files" type="file" multiple accept=".pdf,.png,.jpg,.jpeg" required/></label>:<>
          {tab==='Policies'&&<label>Policy edition<select value={edition} onChange={e=>{setEdition(e.target.value);setResult(undefined)}} required>
            <option value="">Choose an edition</option>{editions.map(p=><option key={p.id} value={p.id}>{p.insurer} · {p.product} · {p.version} · {p.profile} · {p.id.slice(0,6)}</option>)}</select></label>}
          <label>Question<textarea name="question" required maxLength={500} placeholder={tab==='Policies'?'What is the room rent limit?':'Who pays first and what might I owe?'}/></label></>}
        {(enabled?<label className="consent"><input type="checkbox" checked={live} onChange={e=>setLive(e.target.checked)}/>Authorize sending this synthetic {tab==='Documents'?'document':tab==='Policies'?'question and retrieved policy passages':'question'} to Gemini for live processing. Charges may apply.</label>:
          <p>Local processing · Live Gemini is disabled.</p>)}
        <button className="primary">{busy?'Processing…':tab==='Documents'?'Inspect files':tab==='Policies'?'Find clauses':'Analyze question'}</button>
      </fieldset></form>
      {tab==='Policies'&&<details><summary>Index a synthetic policy PDF</summary><form onSubmit={e=>submit(e,true)}><fieldset disabled={busy}>
        {['insurer','product','version'].map(name=><label key={name}>{name}<input name={name} maxLength={name==='version'?64:120} required/></label>)}
        <label>Policy PDF<input type="file" name="file" accept=".pdf" required/></label><button className="primary">Index edition</button>
      </fieldset></form></details>}
      {error&&<div className="alert" role="alert">{error}</div>}
    </section>
    {result&&<section className="card intel-result" aria-live="polite">
      {result.edition&&<h2>Policy edition indexed</h2>}
      {result.intent&&<><h2>Question analysis</h2><small>{result.trace?.mode} processing · {result.trace?.latency_ms} ms</small>
        <p>{result.intent.intents.map(x=>x.toLowerCase().replaceAll('_',' ')).join(' · ')}</p>
        {result.intent.expenses.length ? result.intent.expenses.map((item,index)=>
          <details key={index}><summary>{item.person ?? 'Confirm patient'} · {item.treatment ?? 'Confirm treatment'} · {item.amount}</summary>
            <blockquote>{item.excerpt}</blockquote></details>) :
          <p>{[...result.intent.people,...result.intent.treatments,...result.intent.amounts].join(' · ')}</p>}
        {result.intent.clarification.map(x=><p key={x}>{x}</p>)}</>}
      {result.records&&<><h2>Extracted records</h2><p>{result.mode} processing · Review against your original documents.</p>
        {result.records.map(r=><article key={r.document}><h3>{r.filename}</h3><small>{r.kind.replaceAll('_',' ')} · {r.pages.length} page(s)</small>
          {r.issues.map((x,i)=><p className="notice" key={i}>{x}</p>)}
          {['Record details','Medical information','Financial information'].map((group,index)=>{
            const fields=r.fields.filter(f=>{
              if(['gross','net','tax','discount','advance','outstanding','estimate','primary','secondary','eligible','currency'].includes(f.field))return index===2
              if(['diagnosis','procedure','symptoms','site','findings','code','prescribed'].includes(f.field))return index===1
              return index===0
            })
            return fields.length>0 && <section key={group}>
              <h3>{group}</h3>
              {fields.map((f,i)=><details key={i}><summary>{f.field.replaceAll('_',' ')} · {f.value}</summary><p>Page {f.page} · {f.method}</p><blockquote>{f.quote}</blockquote></details>)}
            </section>
          })}
          {r.items.map((item,i)=><p key={i}>{item.quote} · Page {item.page}</p>)}
          {result.coding_suggestions?.filter(s=>s.document===r.document).map((s,i)=><p className="notice" key={i}>Suggested code for {s.term}: {s.code} · {s.system} {s.version} · {s.source} · Page {s.page}. Human review required.</p>)}
          <details><summary>Source pages and processing steps</summary>{r.trace.map((t,i)=><p key={i}>{t}</p>)}{r.pages.map((p,i)=><pre key={i}>{p}</pre>)}</details>
        </article>)}</>}
      {result.status&&<><h2>{result.status.replaceAll('_',' ').toLowerCase()}</h2><small>{result.mode} processing</small><p>{result.conclusion}</p>{result.required_information?.map(x=><p key={x}>{x}</p>)}
        {result.evidence?.map((e,i)=><article key={i}><a href={'/api/intelligence/policies/'+e.document+'/source#page='+e.page} target="_blank" rel="noreferrer">Open page {e.page}{e.clause?' · Clause '+e.clause:''}</a><blockquote>{e.quote}</blockquote></article>)}</>}
    </section>}
  </section>
}

