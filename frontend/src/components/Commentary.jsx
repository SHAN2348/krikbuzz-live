import { useEffect, useState } from 'react'
import { api } from '../api'
import { BallChip } from './Scoreboard'

/** Three highlights of the latest finished innings. */
export function InningsSummary({ matchId, balls }) {
  const [summary, setSummary] = useState(null)
  const last = balls.at(-1)
  const inningsKey = last ? `${last.cycle}-${last.innings}` : ''

  useEffect(() => {
    let timer
    let stopped = false
    async function load(triesLeft) {
      try {
        const { data } = await api.get(`/matches/${matchId}/summaries`)
        if (!stopped) setSummary(data.summaries[0] ?? null)
      } catch { /* the summary is extra; the feed still works without it */ }
      // The server writes it a few seconds after the innings ends.
      if (!stopped && triesLeft > 0) timer = setTimeout(load, 8000, triesLeft - 1)
    }
    load(3)
    return () => { stopped = true; clearTimeout(timer) }
  }, [matchId, inningsKey])

  if (!summary) return null
  return (
    <details className="panel mb-3" open>
      <summary className="cursor-pointer font-semibold">
        {summary.battingTeam} {summary.runs}/{summary.wickets}: innings highlights
      </summary>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        {summary.highlights.map((line) => <li key={line}>{line}</li>)}
      </ul>
      <p className="mt-2 text-xs text-haze">{summary.source === 'ai' ? 'AI summary' : 'Automatic summary'}</p>
    </details>
  )
}

export default function Commentary({ balls }) {
  if (!balls.length) return <p className="panel text-haze">No balls yet. Commentary appears here as play starts.</p>
  return (
    <ol className="divide-y divide-rail" reversed>
      {[...balls].reverse().slice(0, 60).map((ball) => (
        <li key={ball.seq} data-seq={ball.seq} className="flex gap-3 py-3">
          <BallChip ball={ball} />
          <div className="min-w-0">
            <p className="text-sm text-haze">
              {ball.over - 1}.{ball.ball}, {ball.battingTeam}, {ball.score.runs}/{ball.score.wickets}
            </p>
            <p>{ball.commentary || <span className="text-haze">{ball.bowler} to {ball.batter}</span>}</p>
            {ball.commentarySource && (
              <p className="text-xs text-haze">{ball.commentarySource === 'template' ? 'Automatic line' : 'AI commentary'}</p>
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}
