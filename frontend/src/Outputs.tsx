import { useState, useEffect } from 'react'
import { Download, Headphones } from 'lucide-react'
import { api, url, type Snapshot } from './caseApi'
const languages = { en: 'English', hi: 'Hindi', mr: 'Marathi' }
export function Outputs({ v }: { v: Snapshot }) {
  const [scripts, setScripts] = useState<Record<string, string>>()
  const [lang, setLang] = useState(localStorage.getItem('speech') || 'en')
  const [wav, setWav] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const root = url(v.case_id),
    rev = '?revision=' + v.revision
  useEffect(() => {
    if (v.scenario || !v.totals) return
    api<Record<string, string>>(root + '/transcripts' + rev)
      .then((s) => {
        setScripts(s)
        setLang((k) => (s[k] ? k : Object.keys(s)[0] || ''))
      })
      .catch((e) => setError(e.message))
  }, [root, rev, v.scenario])
  useEffect(
    () => () => {
      if (wav) URL.revokeObjectURL(wav)
    },
    [wav],
  )
  if (v.scenario) return <p className="card">Restore the original calculation to generate files.</p>
  if (!v.totals)
    return <p className="card">A validated estimate is required before generating outputs.</p>
  const files = [
    ['report', 'Financial analysis report'],
    ['summary', 'Contribution summary'],
    ['checklist', 'Missing-document checklist'],
  ]
  const multiple = (v.draft_options?.length || 0) > 1
  async function download(kind: string, member?: string) {
    setBusy(true)
    setError('')
    try {
      const response = await fetch(
        root + '/' + kind + rev + (member ? '&member=' + encodeURIComponent(member) : ''),
        { signal: AbortSignal.timeout(35000) },
      )
      if (!response.ok)
        throw Error('Unable to generate this file. Refresh the analysis and check the evidence.')
      const src = URL.createObjectURL(await response.blob())
      if (kind.startsWith('audio/')) setWav(src)
      else {
        const a = document.createElement('a')
        a.href = src
        a.download =
          'ClaimDesk-' + (multiple && member ? member + '-' : '') + kind.split('/')[1] + '.pdf'
        a.click()
        setTimeout(() => URL.revokeObjectURL(src), 60000)
      }
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <section className="card stack">
        <h2>Generated outputs</h2>
        <p>English drafts for review only. No claim is submitted.</p>
        {error && (
          <div className="alert" role="alert">
            {error}
          </div>
        )}
        {files.map(([kind, title]) => (
          <button
            className="row file"
            disabled={busy}
            key={kind}
            onClick={() => download('pdf/' + kind)}
          >
            {title} · PDF
            <Download size={18} />
          </button>
        ))}
        {v.draft_options?.map((option, i) => {
          const ledger = v.output!.ledgers[i]
          const issuer = (side: 'first' | 'second') =>
            v.sources[i].find((p) => p.terms.provider === ledger[side].terms.provider)?.issuer
          const letters = [
            ['primary', 'Primary pre-authorization draft', issuer('first')],
            ['secondary', 'Secondary coordination draft', issuer('second')],
          ]
          if (option.reimbursement)
            letters.push(['reimbursement', 'Reimbursement request draft', issuer('first')])
          return (
            <section key={option.member} className="stack">
              <b>
                {option.patient} · {option.member}
              </b>
              {option.needed.length ? (
                <p>Missing evidence · {option.needed.join(', ')}.</p>
              ) : (
                letters.map(([kind, title, name]) => (
                  <button
                    type="button"
                    className="row file"
                    key={kind}
                    disabled={busy}
                    aria-label={[option.patient, title, name, 'PDF'].join(' · ')}
                    onClick={() => download('pdf/' + kind, option.member)}
                  >
                    <span>
                      {title}
                      <br />
                      <small>{name} · PDF</small>
                    </span>
                    <Download size={18} />
                  </button>
                ))
              )}
            </section>
          )
        })}
        {v.output?.drafts.map((d, i) => (
          <details key={i}>
            <summary>Review text draft {i + 1}</summary>
            <p>{d}</p>
            <a download="draft.txt" href={'data:text/plain;charset=utf-8,' + encodeURIComponent(d)}>
              Download draft
            </a>
          </details>
        ))}
      </section>
      <section className="card stack">
        <h2>Audio summary</h2>
        <label>
          Language
          <select
            disabled={!scripts || busy}
            value={lang}
            onChange={(e) => {
              setWav('')
              setLang(e.target.value)
            }}
          >
            {Object.entries(languages).map(([key, label]) => (
              <option key={key} value={key} disabled={!scripts?.[key]}>
                {label}
                {scripts && !scripts[key] ? ' · voice unavailable' : ''}
              </option>
            ))}
          </select>
        </label>
        {scripts && !lang && <p>Install eSpeak NG voice data to enable audio.</p>}
        <button
          className="primary"
          disabled={busy || !scripts?.[lang]}
          onClick={() => download('audio/' + lang)}
        >
          <Headphones size={17} />
          {busy ? 'Generating…' : wav ? 'Regenerate audio' : 'Generate audio'}
        </button>
        {wav && (
          <>
            <audio src={wav} controls aria-label="Summary playback" />
            <a href={wav} download={'ClaimDesk-' + lang + '.wav'}>
              Download audio · WAV
            </a>
          </>
        )}
        {scripts?.[lang] && (
          <details>
            <summary>View transcript</summary>
            <p lang={lang}>{scripts[lang]}</p>
          </details>
        )}
      </section>
    </>
  )
}
