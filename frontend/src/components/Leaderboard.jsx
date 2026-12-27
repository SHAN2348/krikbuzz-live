import { useEffect, useState } from 'react'
import { api, errorText } from '../api'
import { useAuth } from '../auth'
import Loading from './Loading'

export default function Leaderboard({ matchId, balls }) {
  const { user } = useAuth()
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const last = balls.at(-1)
  // Points change when an over ends, so refetch whenever a new over appears.
  const overKey = last ? `${last.cycle}-${last.innings}-${last.over}-${last.ball}` : ''

  useEffect(() => {
    api.get(`/matches/${matchId}/leaderboard`)
      .then(({ data }) => { setRows(data.leaderboard); setError('') })
      .catch((e) => setError(errorText(e)))
  }, [matchId, overKey])

  if (error && !rows) return <p role="alert" className="panel text-ball">{error}</p>
  if (!rows) return <Loading what="the leaderboard" />
  if (!rows.length) return <p className="panel text-haze">No points yet. Predict an over to get on the board.</p>
  return (
    <table className="w-full text-left">
      <caption className="sr-only">Prediction leaderboard</caption>
      <thead className="text-haze">
        <tr><th scope="col" className="py-2">Rank</th><th scope="col">Fan</th><th scope="col">Exact</th><th scope="col" className="text-right">Points</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.userId} className={`border-t border-rail ${r.userId === user?.id ? 'bg-stand' : ''}`}>
            <td className="py-2 font-score text-xl">{r.rank}</td>
            <td>{r.name}{r.userId === user?.id && ' (you)'}</td>
            <td>{r.exact}</td>
            <td className="text-right font-score text-xl font-bold">{r.points}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
