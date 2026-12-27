import { useCallback, useEffect, useState } from 'react'
import { api, errorText } from '../api'
import { useAuth } from '../auth'
import LoginPrompt from './LoginPrompt'

const BUCKETS = ['0-5', '6-10', '11+']

/** Overs that have not started yet. The server makes the final decision. */
function openOvers(last) {
  if (!last) return []
  const list = []
  if (last.score.wickets < 10) {
    for (let over = last.over + 1; over <= 20 && list.length < 4; over++) list.push({ innings: last.innings, over })
  }
  if (last.innings === 1) {
    for (let over = 1; list.length < 4; over++) list.push({ innings: 2, over })
  }
  return list
}

export default function Predict({ matchId, balls }) {
  const { user } = useAuth()
  const last = balls.at(-1)
  const choices = openOvers(last)
  const [picked, setPicked] = useState(null)
  const [mine, setMine] = useState([])
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)

  // Default to the second open over: the very next one can start within seconds.
  const selected = choices.find((c) => `${c.innings}-${c.over}` === picked) || choices[1] || choices[0]
  const overKey = last ? `${last.cycle}-${last.innings}-${last.over}` : ''

  const load = useCallback(() => {
    if (!user) return
    api.get(`/matches/${matchId}/predictions/me`).then(({ data }) => setMine(data.predictions)).catch(() => {})
  }, [matchId, user])
  useEffect(load, [load, overKey])

  if (!user) return <LoginPrompt action="predict the next over" />
  if (!selected) return <p className="panel text-haze">No over is open right now. A new one opens shortly.</p>

  async function predict(bucket) {
    setBusy(true)
    setMessage(null)
    try {
      await api.post(`/matches/${matchId}/predictions`, { ...selected, bucket })
      setMessage({ ok: true, text: `Saved: ${bucket} runs in over ${selected.over}, innings ${selected.innings}.` })
      load()
    } catch (e) {
      setMessage({ ok: false, text: errorText(e) })
    }
    setBusy(false)
  }

  return (
    <div className="space-y-4">
      <div className="panel">
        <fieldset>
          <legend className="font-semibold">Which over?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {choices.map((c) => {
              const key = `${c.innings}-${c.over}`
              const active = c === selected
              return (
                <label key={key} className={`cursor-pointer rounded-md border px-3 py-2 has-focus-visible:outline-3 has-focus-visible:outline-gold ${active ? 'border-gold bg-night' : 'border-rail'}`}>
                  <input type="radio" name="over" className="sr-only" checked={active} onChange={() => setPicked(key)} />
                  Over {c.over}{c.innings !== last.innings && ' (2nd innings)'}
                </label>
              )
            })}
          </div>
        </fieldset>
        <p className="mt-4 font-semibold">How many runs in it?</p>
        <div className="mt-2 grid grid-cols-3 gap-2">
          {BUCKETS.map((bucket) => (
            <button key={bucket} className="btn font-score text-2xl" disabled={busy} onClick={() => predict(bucket)}>
              {bucket}
            </button>
          ))}
        </div>
        <p className="mt-2 text-sm text-haze">10 points for the right range, 3 for the range next to it. An over locks at its first ball.</p>
        {message && <p role="status" className={`mt-2 ${message.ok ? 'text-turf' : 'text-ball'}`}>{message.text}</p>}
      </div>
      <div>
        <h2 className="mb-1 font-semibold">Your predictions</h2>
        {mine.length === 0 && <p className="text-haze">None in this match yet.</p>}
        <ul className="divide-y divide-rail">
          {[...mine].reverse().map((p) => (
            <li key={`${p.innings}-${p.over}`} className="flex justify-between gap-3 py-2">
              <span>Innings {p.innings}, over {p.over}: {p.bucket}</span>
              <span className={p.points ? 'text-turf' : 'text-haze'}>
                {p.points === null ? 'Waiting' : `${p.points} points (${p.actualRuns} runs)`}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
