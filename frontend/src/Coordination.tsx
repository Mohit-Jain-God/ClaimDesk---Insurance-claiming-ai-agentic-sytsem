import {useEffect,useRef,useState} from 'react'
import {ArrowLeft, ArrowRight, CheckCircle2, ClipboardList, Headphones, ShieldCheck} from 'lucide-react'
import './coordination.css'

type Entry={member_id:string,treatment:string,amount:string,schedule:string,service_date:string}
type Event={agent:string,tool:string,status:string,started:string,duration_ms?:number,retry?:number,failure?:string,evidence?:string}
type Plan={provider:string,policy_id:string,relationship:string,limit:number,used:number,coinsurance_bps:number,sublimit:number}
type Detail={terms:Plan,deductible_before:number,deductible_applied:number,deductible_after:number,copayment:number,coinsurance:number,oop_relief:number,normal:number,remaining_cover:number}
type Ledger={bill:{gross:number,advance:number,excluded:number,nonpayable:number,adjustment:number},eligible:number,first:Detail,second:Detail,primary:number,balance:number,secondary:number,patient:number}
type Result={ledgers:Ledger[],explanations:string[],drafts:string[],orders:{primary:string,secondary:string,reason:string,rule:string}[],missing:string[]}
type Snapshot={
  status:string,revision:number,events:Event[],plan?:{actions:string[],intents:string[]},request?:{question:string,edition:string,entries:(Entry & {bill?:{gross:number}})[]},
  findings?:{field:string,reason:string,document?:number}[],output?:Result,corrections?:{revision:number,source:string}[],
  records?:{kind:string,fields:{field:string,value:string,page:number,method:string}[]}[],
  sources?:{patient:string,source:string,issuer:string,status:string,waiting_days:number,exclusion:string,terms:Plan & {deductible:number,deductible_used:number,copay:number}}[][],
  codes?:{code:string,source:string}[],clauses?:{evidence?:{page:number,quote:string,clause:string}[]}
}
const blank:Entry={member_id:'',treatment:'',amount:'',schedule:'',service_date:''}
const sample=[{...blank,member_id:'M101',treatment:'Physiotherapy',amount:'30000'},{...blank,member_id:'M102',treatment:'ACL reconstruction',amount:'450000'}]
const money=(n:number)=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',minimumFractionDigits:n%100?2:0}).format(n/100)
const url=(key:string)=>'/api/cases/'+key
const format=(text:string)=>text.toLowerCase().replaceAll('_',' ')
function paise(value:string){
  if(!/^\d{1,12}(\.\d{1,2})?$/.test(value))throw Error('Use a positive INR amount with up to two decimal places.')
  const [rupees,rest='']=value.split('.')
  return Number(rupees+rest.padEnd(2,'0'))
}
function Benefits({item}:{item:Detail}){
  return <section><h3>{item.terms.policy_id}</h3>
    {Object.entries({'Deductible before':item.deductible_before,'Applied':item.deductible_applied,'Deductible left':item.deductible_after,
      Copay:item.copayment,['Coinsurance · '+(item.terms.coinsurance_bps/100)+'%']:item.coinsurance,'OOP relief':item.oop_relief,'Cover left before bill':item.remaining_cover,'Service limit':item.terms.sublimit,Standalone:item.normal}).map(([name,value])=><div className="row" key={name}>{name}<b>{money(value)}</b></div>)}
  </section>
}
function Payment({item,text}:{item:Ledger,text:string}){
  return <>
    <div className="split">{[item.primary,item.secondary,item.patient,item.bill.adjustment].map((v,i)=><div key={i} style={{flex:v}}/>)}</div>
    <div className="shares">{[item.primary,item.secondary,item.patient].map((v,i)=><div key={i}><small>{['Primary','Secondary','Your share'][i]}</small><b>{money(v)}</b></div>)}</div>
    <details><summary>Inspect financial ledger</summary><p>{text}</p>
      <div className="row">Gross {money(item.bill.gross)} · Eligible {money(item.eligible)} · After primary {money(item.balance)}</div>
      <p>Excluded {money(item.bill.excluded)} · Non-payable {money(item.bill.nonpayable)} · Adjustments {money(item.bill.adjustment)} · Advance {money(item.bill.advance)}</p>
      <div className="pair"><Benefits item={item.first}/><Benefits item={item.second}/></div>
    </details>
  </>
}
const keyName='claimdesk-current-case'
export function Coordination({back}:{back:()=>void}){
  const [key,setKey]=useState(sessionStorage.getItem(keyName)||'')
  const [data,setData]=useState<Snapshot>()
  const [busy,setBusy]=useState(!!key)
  const [error,setError]=useState('')
  const [question,setQuestion]=useState('How much will I pay across both plans?')
  const [rows,setRows]=useState<Entry[]>([blank])
  const [follow,setFollow]=useState('')
  const [edition,setEdition]=useState('')
  const [editions,setEditions]=useState<{id:string,title:string,version:string}[]>([])
  const [live,setLive]=useState(false)
  useEffect(()=>{
    fetch('/api/intelligence/policies').then(r=>r.ok?r.json():[]).then(setEditions).catch(()=>setEditions([]))
  },[])
  const files=useRef<HTMLInputElement>(null)
  const [load,setLoad]=useState(0)
  const waiting=data?.status.startsWith('WAITING')
  const result=data?.status==='COMPLETED'?data.output:undefined
  useEffect(()=>{
    if(!key)return
    let done=false,timer:number
    async function refresh(){
      try{
        const r=await fetch(url(key))
        if(!r.ok)throw Error('Case unavailable. Start a new case or check the server.')
        const s:Snapshot=await r.json()
        if(done)return
        setData(s)
        if(['PROCESSING','CREATED','VALIDATING','RETRYING'].includes(s.status)){
          timer=window.setTimeout(refresh,450)
        }else{
          if(s.request){
            setRows(s.request.entries.map(x=>({...x,service_date:x.service_date||'',amount:x.bill?String(x.bill.gross/100):''})))
            setQuestion(s.request.question)
            setEdition(s.request.edition)
          }
          setBusy(false)
        }
      }catch(e){if(!done){setBusy(false);setError((e as Error).message)}}
    }
    refresh()
    return ()=>{done=true;clearTimeout(timer)}
  },[key,load])
  function reset(){
    setEdition('');setLive(false)
    sessionStorage.removeItem(keyName);setKey('');setData(undefined);setRows([blank]);setError('');setFollow('');setQuestion('How much will I pay across both plans?')
  }
  async function submit(){
    if(busy)return
    setBusy(true);setError('');setFollow('')
    try{
      const id=key||crypto.randomUUID()
      const body=new FormData()
      body.set('request',JSON.stringify({question,edition,mode:live?'live':'local',consent:live,entries:rows.map(({member_id,treatment,service_date,schedule,amount})=>({member_id,treatment,service_date:service_date||null,schedule,bill:amount?{gross:paise(amount)}:null}))}))
      setLive(false)
      if(waiting)body.set('revision',String(data!.revision))
      for(const f of files.current?.files||[])body.append('documents',f)
      const response=await fetch(url(id),{method:'POST',body})
      if(!response.ok)throw Error((await response.json()).detail||'Check case details.')
      if(files.current)files.current.value=''
      sessionStorage.setItem(keyName,id);setData(undefined);setKey(id);setLoad(n=>n+1)
    }catch(e){setBusy(false);setError((e as Error).message)}
  }
  async function explain(){
    try{
      const r=await fetch(url(key)+'/explain',{method:'POST'})
      if(!r.ok)throw Error()
      setFollow((await r.json()).join(' '));setLoad(n=>n+1)
    }catch{setError('Unable to retrieve this ledger.')}
  }
  const events=data?.events||[]
  const last=events.at(-1)
  const pending=data?.plan?.actions.filter(a=>!events.some(e=>e.status==='checked'&&e.tool===({documents:'extract',coding:'suggest',insurance:'benefits',policy:'clauses',calculate:'estimate',draft:'explain',checklist:'explain'} as Record<string,string>)[a]))
  const status=data?format(data.status):busy?'processing':'Ready to start'
  return <div className="coord intel">
    <div className="row"><button className="back" onClick={back}><ArrowLeft size={16}/>Back home</button>{key&&!busy&&<button className="link" onClick={reset}>New case</button>}</div>
    <h1>Coordinate <span>two plans</span></h1>
    <p>Check fictional memberships and estimate your share. No benefits are used.</p>
    {error&&<p role="alert">{error} {key&&<button className="link" onClick={()=>{setError('');setLoad(n=>n+1)}}>Refresh case</button>}</p>}
    <div className="layout"><div>
    {data?.findings?.map((f,i)=><div className="hold" key={i}><strong>{f.document?'Document '+f.document:format(f.field)}</strong> · {f.reason}</div>)}
    {data?.status==='FAILED'&&<div className="hold">Analysis stopped safely. Review the activity and start a new case.</div>}
    {(!key||waiting)&&<form className="card" onSubmit={e=>{e.preventDefault();submit()}}>
      <fieldset disabled={busy}><h2>{waiting?'Confirm the missing details':'Case details'}</h2>
        {!key&&<nav><button type="button" onClick={()=>setRows(sample)}>Try household</button><button type="button" onClick={()=>setRows([{...blank,member_id:'M108',treatment:'MRI',amount:'45000'}])}>Try missing schedule</button></nav>}
        <label>Question<textarea value={question} required maxLength={500} onChange={e=>setQuestion(e.target.value)}/></label>
        {!!editions.length&&<label>Policy source<select value={edition} onChange={e=>setEdition(e.target.value)}><option value="">Campus demo · estimates and benefits</option>{editions.map(e=><option key={e.id} value={e.id}>{e.title} · {e.version} · wording only</option>)}</select></label>}
        {rows.map((row,i)=><section key={i} className="person">
          <div className="row"><b>Member {i+1}</b>{rows.length>1&&<button className="link" type="button" onClick={()=>setRows(rows.filter((_,j)=>j!==i))}>Remove</button>}</div>
          <div className="pair">{(['member_id','treatment','amount','service_date','schedule'] as const).map((name,j)=>
            <label key={name}>{['Member ID','Treatment','Bill total (₹)','Service date','Schedule reference'][j]}
              <input value={row[name]} type={j===3?'date':'text'} placeholder={['M103','MRI','98000','','If required'][j]} onChange={e=>setRows(rows.map((r,k)=>i===k?{...r,[name]:e.target.value}:r))}/>
            </label>)}</div>
          {row.member_id==='M108'&&<small>Demo schedule reference S108. Enter it when prompted.</small>}
        </section>)}
        {rows.length<6&&<button type="button" className="link" onClick={()=>setRows([...rows,blank])}>+ Add member</button>}
        {rows.length===1&&<label>{waiting?'Replace evidence set':'Optional documents'}<input type="file" multiple accept=".pdf,.png,.jpg,.jpeg" ref={files}/></label>}
        <small>Use synthetic files only. Up to 3 files, 5 MB each. Leave bill blank to use a labelled total. Default service date 1 June 2026.</small>
        <label className="consent"><input type="checkbox" checked={live} onChange={e=>setLive(e.target.checked)}/> Allow Gemini to plan this request using my synthetic question only</label>
        <button className="primary">{busy?'Processing…':waiting?'Resume analysis':'Run analysis'}<ArrowRight size={16}/></button>
      </fieldset></form>}
    {result&&<div className="card"><h2 className="row">Analysis complete <ShieldCheck color="#087864"/></h2>
      {result.ledgers.length>0&&<p>Combined bills · <b>{money(result.ledgers.reduce((a,b)=>a+b.bill.gross,0))}</b></p>}
      {result.orders.map((o,i)=><section key={i} className="person">
        <h3>{data?.sources?.[i][0].patient} · {o.primary} → {o.secondary}</h3>
        <small>{o.reason} {o.rule}</small>
        {result.ledgers[i]&&<Payment item={result.ledgers[i]} text={result.explanations[i]}/>}
        {data?.sources?.[i].map(p=><details key={p.issuer} open={!result.ledgers.length}><summary>{p.issuer} · {p.status} · {p.terms.relationship}</summary>
          <p>Waiting period {p.waiting_days} days · Excludes {p.exclusion.toLowerCase()}. Remaining cover {money(p.terms.limit-p.terms.used)}. Deductible left {money(p.terms.deductible-p.terms.deductible_used)}. Copay {money(p.terms.copay)} and {p.terms.coinsurance_bps/100}% coinsurance.</p><small>{p.source}</small></details>)}
      </section>)}
      {data?.plan?.actions.includes('checklist')&&<p>Missing evidence · {result.missing.join(', ')||'None on the demo checklist'}</p>}
      {data?.clauses?.evidence?.map((c,i)=><p key={i}>Page {c.page} · {c.clause} · {c.quote}</p>)}
      {data?.codes?.map(c=><p key={c.code}>Review suggestion · {c.code} · {c.source}</p>)}
      {result.ledgers.length>0&&<nav><button onClick={explain}>Explain my share</button>
        {'speechSynthesis' in window&&<button onClick={()=>{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(result.explanations.join(' '));const voice=speechSynthesis.getVoices().find(v=>v.localService&&v.lang.startsWith('en'));if(!voice){setError('No local English voice installed.');return}u.voice=voice;speechSynthesis.speak(u)}}><Headphones size={16}/>Listen locally</button>}</nav>}
      {follow&&<p>{follow}</p>}
      {result.drafts.map((d,i)=><details key={i}><summary>Review draft {i+1}</summary><p>{d}</p><a download={'draft-'+(i+1)+'.txt'} href={'data:text/plain;charset=utf-8,'+encodeURIComponent(d)}>Download draft</a></details>)}
    </div>}
    {!!data?.records?.length&&<section className="card"><h2>Document evidence</h2>{data.records.map((r,i)=><details key={i} open><summary>{i+1} · {format(r.kind)}</summary>{r.fields.map((f,j)=><p key={j}>{f.field} · {f.value}<small>Page {f.page} · {f.method}</small></p>)}</details>)}</section>}
    </div>
    <aside className="card"><h2><ClipboardList size={19}/> Case activity</h2>
      <strong role="status">{status}</strong>
      {!key&&<p>Try M101 or M102, or upload a labelled invoice. The campus demo checks Cedar Health and Harbour Care independently.</p>}
      {busy&&last&&<p>{last.agent} · {format(last.tool)}</p>}
      {data?.plan&&<p>Plan · {data.plan.actions.join(' · ')}</p>}
      {(busy||waiting)&&!!pending?.length&&<small>Pending · {pending.join(', ')}</small>}
      {data?.corrections?.map(c=><small key={c.revision}>Revision {c.revision} · {c.source}</small>)}
      {!!events.length&&<details open={busy||window.innerWidth>540}><summary>Execution timeline</summary>{events.filter(e=>e.status!=='started').map((e,i)=><div className="activity" key={i}>
        {e.failure?<b>!</b>:<CheckCircle2 size={15}/>}<div>{e.agent} · {format(e.tool)}{e.retry?' · retry '+e.retry:''}
        <small>{e.failure||e.evidence} {e.duration_ms!==undefined?e.duration_ms+' ms':''}</small></div></div>)}</details>}
    </aside></div>
  </div>
}
