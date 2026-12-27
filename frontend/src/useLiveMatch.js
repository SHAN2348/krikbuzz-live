import { useCallback, useEffect, useRef, useState } from 'react'
import { api, errorText, WS_URL } from './api'

const KEEP_BALLS = 150

function mergeBalls(old, incoming) {
  const bySeq = new Map(old.map((b) => [b.seq, b]))
  for (const ball of incoming) bySeq.set(ball.seq, { ...bySeq.get(ball.seq), ...ball })
  return [...bySeq.values()].sort((a, b) => a.seq - b.seq).slice(-KEEP_BALLS)
}

const mergeChat = (old, incoming) =>
  [...new Map([...old, ...incoming].map((m) => [m.id, m])).values()]
    .sort((a, b) => a.id - b.id).slice(-100)

/**
 * One live match: loads history, then follows the WebSocket.
 * After a drop it reconnects with `since=<last seq seen>`, so the server replays
 * missed balls in order before sending new ones.
 */
export function useLiveMatch(matchId) {
  const [summary, setSummary] = useState(null)
  const [balls, setBalls] = useState([])
  const [chat, setChat] = useState([])
  const [status, setStatus] = useState('connecting')
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const lastSeq = useRef(0)
  const ballsRef = useRef([])
  ballsRef.current = balls

  const refreshSummary = useCallback(
    () => api.get(`/matches/${matchId}`).then(({ data }) => setSummary(data)).catch(() => {}),
    [matchId],
  )

  useEffect(() => {
    let socket
    let retry
    let watchdog
    let delay = 1000
    let stopped = false
    setError('')
    setBalls([])
    setChat([])
    setSummary(null)

    const addBalls = (incoming) => {
      for (const ball of incoming) lastSeq.current = Math.max(lastSeq.current, ball.seq)
      setBalls((old) => mergeBalls(old, incoming))
    }

    const loadChat = () =>
      api.get(`/matches/${matchId}/chat`)
        .then(({ data }) => !stopped && setChat((old) => mergeChat(old, data.messages)))
        .catch(() => {})

    // Commentary and chat have no replay on the socket, so fetch what we missed.
    const catchUp = () => {
      const bare = ballsRef.current.find((b) => !b.commentary)
      if (bare) {
        api.get(`/matches/${matchId}/balls`, { params: { since: bare.seq - 1 } })
          .then(({ data }) => !stopped && addBalls(data.balls)).catch(() => {})
      }
      loadChat()
    }

    function connect() {
      if (stopped) return
      socket = new WebSocket(`${WS_URL}/ws?matchId=${encodeURIComponent(matchId)}&since=${lastSeq.current}`)
      const alive = () => {
        clearTimeout(watchdog) // a silent socket (phone slept) is replaced
        watchdog = setTimeout(() => socket.close(), 20000)
      }
      socket.onopen = () => {
        delay = 1000
        setStatus('live')
        alive()
        catchUp()
      }
      socket.onmessage = (event) => {
        alive()
        const message = JSON.parse(event.data)
        if (message.type === 'ball') addBalls([message])
        else if (message.type === 'chat') setChat((old) => mergeChat(old, [message]))
        else if (message.type === 'commentary') {
          setBalls((old) => old.map((b) => (b.seq === message.ballSeq
            ? { ...b, commentary: message.text, commentarySource: message.source } : b)))
        }
      }
      socket.onclose = () => {
        clearTimeout(watchdog)
        if (stopped) return
        setStatus('reconnecting')
        retry = setTimeout(connect, delay)
        delay = Math.min(delay * 2, 10000)
      }
    }

    async function start() {
      setStatus('connecting')
      try {
        const { data } = await api.get(`/matches/${matchId}`)
        const since = Math.max(0, data.lastSeq - 60)
        const history = await api.get(`/matches/${matchId}/balls`, { params: { since } })
        if (stopped) return
        setSummary(data)
        lastSeq.current = since
        addBalls(history.data.balls)
        loadChat()
        connect()
      } catch (e) {
        if (!stopped) {
          setStatus('offline')
          setError(e.response?.status === 404 ? 'This match does not exist.' : errorText(e))
        }
      }
    }
    start()

    return () => {
      stopped = true
      clearTimeout(retry)
      clearTimeout(watchdog)
      socket?.close()
    }
  }, [matchId, attempt])

  // The first innings total and the target come from the summary.
  const last = balls.at(-1)
  const inningsKey = last ? `${last.cycle}-${last.innings}` : ''
  useEffect(() => {
    if (inningsKey) refreshSummary()
  }, [inningsKey, refreshSummary])

  return { summary, balls, chat, status, error, retry: () => setAttempt((n) => n + 1) }
}
