import { Link, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import AuthPage from './pages/AuthPage'
import Home from './pages/Home'
import Match from './pages/Match'

export default function App() {
  const { user, logout } = useAuth()
  return (
    <>
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:bg-gold focus:p-2 focus:text-night">
        Skip to content
      </a>
      <header className="border-b border-rail">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-2">
          <Link to="/" className="font-score text-2xl font-bold">
            Krikbuzz Live
          </Link>
          {user ? (
            <div className="flex items-center gap-3">
              <span className="max-w-32 truncate text-haze">{user.name}</span>
              <button className="btn-quiet" onClick={logout}>Log out</button>
            </div>
          ) : (
            <Link className="btn-quiet" to="/login">Log in</Link>
          )}
        </div>
      </header>
      <main id="content" className="mx-auto max-w-5xl px-4 py-4">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<AuthPage key="login" mode="login" />} />
          <Route path="/signup" element={<AuthPage key="signup" mode="signup" />} />
          <Route path="/match/:matchId/:tab?" element={<Match />} />
          <Route path="*" element={<p>Page not found. <Link className="underline" to="/">Go to matches</Link></p>} />
        </Routes>
      </main>
    </>
  )
}
