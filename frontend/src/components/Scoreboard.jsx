export function ballMark(ball) {
  if (ball.wicket) return { text: 'W', style: 'bg-ball text-white', label: 'wicket' }
  if (ball.extraType === 'wide') return { text: 'Wd', style: 'border border-haze', label: 'wide' }
  if (ball.extraType === 'noball') return { text: 'Nb', style: 'border border-haze', label: 'no ball' }
  if (ball.extraType) return { text: `${ball.extraRuns}lb`, style: 'border border-haze', label: `${ball.extraRuns} leg bye` }
  if (ball.runsBat === 4 || ball.runsBat === 6)
    return { text: String(ball.runsBat), style: 'bg-gold text-night', label: ball.runsBat === 4 ? 'four' : 'six' }
  return { text: String(ball.runs), style: 'bg-rail', label: `${ball.runs} ${ball.runs === 1 ? 'run' : 'runs'}` }
}

export function BallChip({ ball }) {
  const mark = ballMark(ball)
  return (
    <span className={`drop-in inline-flex size-10 shrink-0 items-center justify-center rounded-full font-score text-lg font-bold ${mark.style}`}>
      <span aria-hidden="true">{mark.text}</span>
      <span className="sr-only">{mark.label}</span>
    </span>
  )
}

export default function Scoreboard({ summary, balls, status }) {
  const last = balls.at(-1)
  const first = summary.innings.find((i) => i.number === 1)
  const chasing = last?.innings === 2 && first
  const need = chasing ? first.runs + 1 - last.score.runs : 0
  const [ov, b] = (last?.score.overs || '0.0').split('.').map(Number)
  const ballsLeft = 120 - (ov * 6 + b)
  const thisOver = last
    ? balls.filter((x) => x.cycle === last.cycle && x.innings === last.innings && x.over === last.over)
    : []

  return (
    <section aria-label="Scoreboard" className="panel">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-haze">{summary.teams[0]} v {summary.teams[1]}</h1>
        <p role="status" className="flex items-center gap-2 text-sm">
          <span aria-hidden="true" className={`size-2 rounded-full ${status === 'live' ? 'bg-turf' : 'bg-gold'}`} />
          {status === 'live' ? 'Connected' : status === 'connecting' ? 'Connecting' : 'Reconnecting'}
        </p>
      </div>
      {last ? (
        <>
          <p className="mt-2 text-xl font-semibold">{last.battingTeam}</p>
          <p className="whitespace-nowrap font-score font-bold leading-none tabular-nums">
            <span className="text-6xl sm:text-8xl">{last.score.runs}/{last.score.wickets}</span>
            <span className="ml-3 text-2xl text-haze sm:text-3xl">{last.score.overs} overs</span>
          </p>
          <p className="mt-2 text-haze">
            Run rate {last.score.runRate.toFixed(2)}
            {chasing && need > 0 && ballsLeft > 0 && <span className="text-gold">. Need {need} from {ballsLeft} balls</span>}
          </p>
          {last.innings === 2 && first && <p className="text-haze">{first.battingTeam} made {first.runs}/{first.wickets}</p>}
          <p className="mt-1 text-sm text-haze">Last ball: {last.bowler} to {last.batter}</p>
          <div className="mt-3 flex flex-wrap items-center gap-2" aria-label={`Over ${last.over}`}>
            <span className="mr-1 text-haze">Over {last.over}</span>
            {thisOver.map((x) => <BallChip key={x.seq} ball={x} />)}
          </div>
          {/* Screen readers hear only the big moments, not every ball. */}
          <p className="sr-only" aria-live="polite">
            {last.wicket ? `Wicket. ${last.playerOut} is out. ${last.score.runs} for ${last.score.wickets}.`
              : last.runsBat === 4 || last.runsBat === 6 ? `${last.runsBat === 4 ? 'Four' : 'Six'} by ${last.batter}.` : ''}
          </p>
        </>
      ) : (
        <p className="mt-3 text-haze">Waiting for the first ball.</p>
      )}
    </section>
  )
}
