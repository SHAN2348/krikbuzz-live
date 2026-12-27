import { useEffect, useRef, useState } from 'react'
import { api, errorText } from '../api'
import { useAuth } from '../auth'
import LoginPrompt from './LoginPrompt'

export default function Chat({ matchId, messages }) {
  const { user } = useAuth()
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const box = useRef(null)

  useEffect(() => {
    box.current?.scrollTo({ top: box.current.scrollHeight })
  }, [messages.length])

  async function send(event) {
    event.preventDefault()
    if (!text.trim()) return
    setBusy(true)
    setError('')
    try {
      await api.post(`/matches/${matchId}/chat`, { text })
      setText('') // the message itself arrives over the WebSocket
    } catch (e) {
      setError(errorText(e))
    }
    setBusy(false)
  }

  return (
    <div className="space-y-3">
      <ul ref={box} tabIndex={0} aria-label="Fan chat messages" aria-live="polite" className="panel h-80 space-y-2 overflow-y-auto">
        {messages.length === 0 && <li className="text-haze">No messages yet. Say something about the match.</li>}
        {messages.map((m) => (
          <li key={m.id} className="break-words">
            <span className={`font-semibold ${m.userId === user?.id ? 'text-gold' : 'text-turf'}`}>{m.name}</span>{' '}
            {m.text}
          </li>
        ))}
      </ul>
      {user ? (
        <form onSubmit={send} className="flex gap-2">
          <label className="sr-only" htmlFor="chat-text">Message</label>
          <input id="chat-text" className="field" value={text} maxLength={500} placeholder="Write a message"
            onChange={(e) => setText(e.target.value)} />
          <button className="btn" disabled={busy || !text.trim()}>{busy ? 'Sending' : 'Send'}</button>
        </form>
      ) : (
        <LoginPrompt action="chat" />
      )}
      {error && <p role="alert" className="text-ball">{error}</p>}
    </div>
  )
}
