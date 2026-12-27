import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorText } from '../api'
import Loading from '../components/Loading'

export default function Home() {
  const [matches, setMatches] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let timer
    let stopped = false
    async function load() {
      try {
        const { data } = await api.get('/matches')
        if (stopped) return
        setMatches(data.matches)
        setError('')
      } catch (e) {
        if (!stopped) setError(errorText(e))
      }
      if (!stopped) timer = setTimeout(load, 5000)
    }
    load()
    return () => { stopped = true; clearTimeout(timer) }
  }, [])

  return (
    <>
      <h1 className="mb-4 font-score text-4xl font-bold">Matches</h1>
      {error && <p role="alert" className="mb-3 text-ball">{error}</p>}
      {!matches && !error && <Loading what="matches" />}
      {matches?.length === 0 && <p className="panel text-haze">No match yet. It starts within a few seconds.</p>}
      <ul className="grid gap-3 sm:grid-cols-2">
        {matches?.map((m) => (
          <li key={m.id}>
            <Link to={`/match/${m.id}`} className="panel block hover:outline hover:outline-rail">
              <p className="flex items-center gap-2 text-sm text-haze">
                {m.status === 'live' && <span className="size-2 rounded-full bg-ball" aria-hidden="true" />}
                {m.status === 'live' ? 'Live now' : m.status}
              </p>
              {m.teams.map((team, index) => {
                const inn = m.innings.find((i) => i.number === index + 1)
                const batted = inn && (inn.overs !== '0.0' || inn.runs > 0)
                return (
                  <p key={team} className="mt-1 flex items-baseline justify-between gap-2">
                    <span className="text-lg font-semibold">{team}</span>
                    <span className="font-score text-2xl font-bold tabular-nums">
                      {batted ? `${inn.runs}/${inn.wickets}` : 'Yet to bat'}
                      {batted && <span className="ml-2 text-base font-normal text-haze">{inn.overs} ov</span>}
                    </span>
                  </p>
                )
              })}
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
