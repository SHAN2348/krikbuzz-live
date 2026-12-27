import { useEffect, useState } from 'react'

export default function Loading({ what = 'the match' }) {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 4000)
    return () => clearTimeout(timer)
  }, [])
  return (
    <p role="status" className="panel text-haze">
      Loading {what}…{slow && ' The free server was asleep and is waking up. This can take about a minute.'}
    </p>
  )
}
