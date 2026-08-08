import { useState } from 'react'
import { Flame, MessageCircle, Loader2, Wand2 } from 'lucide-react'
import { classify } from '../api'

const EXAMPLES = [
  { label: 'Pick an example…', text: '' },
  { label: 'Anti-government', text: 'Yo chor sarkar lai hataunu parxa, aba youth jagne bela aayo!' },
  { label: 'Protest slogan', text: 'No not again, enough is enough!' },
  { label: 'Not protest', text: 'Wow what a beautiful song, congratulations to all the team' },
]

export default function LiveClassifier() {
  const [text, setText] = useState('')
  const [res, setRes] = useState(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  const run = async () => {
    setLoading(true); setErr(''); setRes(null)
    try {
      setRes(await classify(text))
    } catch {
      setErr('Could not reach the model API. Is the backend running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  const isProtest = res && res.label === 'Protest'
  const pct = res ? Math.round(res.protest_prob * 100) : 0

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Live classifier</h1>
        <p className="page-sub">Paste a comment in Romanized Nepali, Nepali, English, or a mix — the model predicts whether it is protest-related.</p>
      </header>

      <div className="card">
        <select
          onChange={(e) => setText(e.target.value)}
          style={{ maxWidth: 280, marginBottom: 'var(--s4)' }}
          defaultValue=""
        >
          {EXAMPLES.map((e, i) => <option key={i} value={e.text}>{e.label}</option>)}
        </select>

        <textarea
          rows={5}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type or paste a comment here…"
        />

        <div className="row" style={{ marginTop: 'var(--s4)' }}>
          <button className="btn" onClick={run} disabled={loading || !text.trim()}>
            {loading ? <Loader2 size={16} className="spin" /> : <Wand2 size={16} />}
            Classify
          </button>
          {err && <span style={{ color: 'var(--primary)' }}>{err}</span>}
        </div>

        {res && (
          <div className={`result ${isProtest ? 'protest' : 'non'}`}>
            <div className="result-prob">{pct}%</div>
            <div className="result-info">
              <div className="result-label">
                {isProtest ? <Flame size={18} style={{ display: 'inline', verticalAlign: 'middle', marginRight: 6 }} /> : <MessageCircle size={18} style={{ display: 'inline', verticalAlign: 'middle', marginRight: 6 }} />}
                {res.label}
              </div>
              <div className="result-desc">
                {isProtest
                  ? 'This comment shows markers of protest-related discourse.'
                  : 'This comment does not appear to be protest-related.'}
              </div>
              <div className="meter">
                <div className="meter-fill" style={{ width: `${pct}%`, background: isProtest ? 'var(--protest)' : 'var(--non)' }} />
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  )
}
