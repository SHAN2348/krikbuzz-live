import { useEffect, useRef, useState } from 'react'
import { api, errorText } from '../api'

const EXAMPLES = ['Who is the top scorer?', 'What is the score?', 'Who has the most wickets?', 'What happened in the last over?']
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition

function speak(text) {
  if (!window.speechSynthesis) return
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
}

export default function Ask({ matchId }) {
  const [question, setQuestion] = useState('')
  const [log, setLog] = useState([])
  const [busy, setBusy] = useState(false)
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const mic = useRef(null)

  useEffect(() => () => { mic.current?.abort(); window.speechSynthesis?.cancel() }, [])

  async function ask(text, aloud = false) {
    const q = text.trim()
    if (!q) return
    setBusy(true)
    setError('')
    try {
      const { data } = await api.post(`/matches/${matchId}/ask`, { question: q })
      setLog((old) => [{ id: Date.now(), q, a: data.answer }, ...old].slice(0, 10))
      setQuestion('')
      if (aloud) speak(data.answer) // a spoken question gets a spoken answer
    } catch (e) {
      setError(errorText(e))
    }
    setBusy(false)
  }

  function listen() {
    const recogniser = new Recognition()
    mic.current = recogniser
    recogniser.lang = 'en-IN'
    recogniser.onresult = (event) => {
      const heard = event.results[0][0].transcript
      setQuestion(heard)
      ask(heard, true)
    }
    recogniser.onerror = (event) => setError(event.error === 'not-allowed'
      ? 'Allow microphone access to ask by voice, or type your question.'
      : 'I did not catch that. Try again or type your question.')
    recogniser.onend = () => setListening(false)
    setError('')
    setListening(true)
    recogniser.start()
  }

  return (
    <div className="space-y-3">
      <form onSubmit={(e) => { e.preventDefault(); ask(question) }} className="flex flex-wrap gap-2">
        <label className="sr-only" htmlFor="question">Question about this match</label>
        <input id="question" className="field min-w-48 flex-1" value={question} maxLength={300}
          placeholder="Ask about this match" onChange={(e) => setQuestion(e.target.value)} />
        <button className="btn" disabled={busy || !question.trim()}>{busy ? 'Checking' : 'Ask'}</button>
        {Recognition && (
          <button type="button" className="btn-quiet" onClick={listen} disabled={listening || busy}>
            {listening ? 'Listening…' : 'Ask by voice'}
          </button>
        )}
      </form>
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((e) => (
          <button key={e} className="btn-quiet text-sm" disabled={busy} onClick={() => ask(e)}>{e}</button>
        ))}
      </div>
      {error && <p role="alert" className="text-ball">{error}</p>}
      <ul aria-live="polite" className="space-y-2">
        {log.map((item) => (
          <li key={item.id} className="panel">
            <p className="text-haze">{item.q}</p>
            <p className="mt-1 text-lg">{item.a}</p>
          </li>
        ))}
      </ul>
      <p className="text-sm text-haze">Answers come only from the balls of the current match.</p>
    </div>
  )
}
