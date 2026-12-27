import { Link, useLocation } from 'react-router-dom'

export default function LoginPrompt({ action }) {
  const { pathname } = useLocation()
  return (
    <p className="panel flex flex-wrap items-center justify-between gap-3">
      <span>Log in to {action}.</span>
      <Link className="btn" to="/login" state={{ from: pathname }}>Log in</Link>
    </p>
  )
}
