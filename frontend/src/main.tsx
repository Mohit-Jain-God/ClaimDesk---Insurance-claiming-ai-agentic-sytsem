import { useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { CircleHelp, X, ShieldCheck } from 'lucide-react'
import '@fontsource-variable/inter'
import { Home } from './Home'
import { Dashboard } from './Dashboard'
import { Intelligence } from './Intelligence'
import { Coordination } from './Coordination'
import type { Report } from './api'
import './styles.css'

function App() {
  const [report, setReport] = useState<Report>()
  const [workspace, setWorkspace] = useState(false)
  const [coordination, setCoordination] = useState(location.hash==='#coordination')
  const help = useRef<HTMLDialogElement>(null)
  function navigate(next?: Report) {
    setReport(next)
    window.scrollTo(0, 0)
    requestAnimationFrame(() => document.querySelector('h1')?.focus())
  }
  return <>
    <header><div className="frame nav">
      <div className="brand"><img src="/mark.svg" alt="" width="32"/>ClaimDesk</div>
      <span className="mode"><i/>{coordination?'Coordination':workspace?'Intelligence workspace':'Local mode'}</span>
      <button className="help" onClick={() => help.current?.showModal()} aria-label="How it works">
        <CircleHelp size={18}/><span>How it works</span>
      </button>
    </div></header>
    <main className="frame">
      {coordination ? <Coordination back={()=>{setCoordination(false);location.hash='';navigate()}}/> :
        workspace ? <Intelligence back={() => {setWorkspace(false);navigate()}}/> :
        report ? <Dashboard report={report} reset={() => navigate()}/> :
        <><button className="workspace-entry" onClick={()=>{setCoordination(true);location.hash='coordination';window.scrollTo(0,0)}}>Coordinate two plans →</button>
          <Home complete={navigate} showHelp={() => help.current?.showModal()}/>
          <button className="workspace-entry" onClick={()=>{setWorkspace(true);window.scrollTo(0,0)}}>Open document &amp; policy workspace →</button></>}
    </main>
    <footer className="frame"><ShieldCheck size={16}/> Simulation only · No claims are submitted</footer>
    <dialog ref={help} aria-labelledby="help-heading">
      <div className="row"><h2 id="help-heading">How it works</h2>
        <button aria-label="Close" onClick={() => help.current?.close()}><X size={20}/></button></div>
      <p>Choose a sample or add fictional documents for one eligible bill. Each page needs at least one of these labelled lines in English.</p>
      <pre>{'Eligible amount: INR 12000\nPrimary paid: INR 6000\nSecondary normal: INR 4500'}</pre>
      <p>Use each label once. Enter any missing amounts manually. The secondary normal benefit is what the second plan would pay on the original eligible amount.</p>
      <p>Ask about your share or either plan. Local rules limit the second payment to the remaining balance. This demo cannot check policy terms or confirm eligibility.</p>
      <p>Use up to three files, six pages total and images up to 12 MP. Check scanned amounts against the original.</p>
      <a href="/samples/hospital.pdf" download>Download an example PDF</a>
    </dialog>
  </>
}

createRoot(document.getElementById('root')!).render(<App/>)
