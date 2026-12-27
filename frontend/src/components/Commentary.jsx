import { BallChip } from './Scoreboard'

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
              <p className="text-xs text-haze">{ball.commentarySource === 'ai' ? 'AI commentary' : 'Automatic line'}</p>
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}
