import { useState } from 'react'
import { NavLink, useParams } from 'react-router-dom'
import { api, errorText } from '../api'
import { useAuth } from '../auth'
import Ask from '../components/Ask'
import Chat from '../components/Chat'
import Commentary, { InningsSummary } from '../components/Commentary'
import Leaderboard from '../components/Leaderboard'
import Loading from '../components/Loading'
import Predict from '../components/Predict'
import Scoreboard from '../components/Scoreboard'
import { useLiveMatch } from '../useLiveMatch'

const TABS = [['', 'Commentary'], ['predict', 'Predict'], ['leaderboard', 'Leaders'], ['chat', 'Chat'], ['ask', 'Ask']]

function AdminControls({ matchId }) {
  const [note, setNote] = useState('')
  const bowl = () => api.post(`/matches/${matchId}/simulate`, { balls: 1 })
    .then(() => setNote('One ball bowled.'))
    .catch((e) => setNote(errorText(e)))
  return (
    <div className="mt-3 flex items-center gap-3">
      <button className="btn-quiet" onClick={bowl}>Bowl a ball (admin)</button>
      <span role="status" className="text-sm text-haze">{note}</span>
    </div>
  )
}

export default function Match() {
  const { matchId, tab = '' } = useParams()
  const { user } = useAuth()
  const { summary, balls, chat, status, error, retry } = useLiveMatch(matchId)

  if (error) {
    return (
      <div role="alert" className="panel space-y-3">
        <p>{error}</p>
        <button className="btn" onClick={retry}>Try again</button>
      </div>
    )
  }
  if (!summary) return <Loading />

  return (
    <div className="gap-4 lg:grid lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:items-start">
      <div className="lg:sticky lg:top-4">
        <Scoreboard summary={summary} balls={balls} status={status} />
        {user?.role === 'admin' && <AdminControls matchId={matchId} />}
      </div>
      <div className="mt-4 lg:mt-0">
        <nav aria-label="Match sections" className="mb-3 flex border-b border-rail">
          {TABS.map(([path, label]) => (
            <NavLink key={label} end to={`/match/${matchId}${path && `/${path}`}`} replace
              className={({ isActive }) => `flex-1 py-3 text-center text-sm font-medium sm:text-base ${isActive ? 'border-b-3 border-gold text-chalk' : 'text-haze'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        {tab === 'predict' ? <Predict matchId={matchId} balls={balls} />
          : tab === 'leaderboard' ? <Leaderboard matchId={matchId} balls={balls} />
          : tab === 'chat' ? <Chat matchId={matchId} messages={chat} />
          : tab === 'ask' ? <Ask matchId={matchId} />
          : (
            <>
              <InningsSummary matchId={matchId} balls={balls} />
              <Commentary balls={balls} />
            </>
          )}
      </div>
    </div>
  )
}
