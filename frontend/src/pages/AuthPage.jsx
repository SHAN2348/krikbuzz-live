import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api, errorText } from '../api'
import { useAuth } from '../auth'

export default function AuthPage({ mode }) {
  const signup = mode === 'signup'
  const { login } = useAuth()
  const navigate = useNavigate()
  const from = useLocation().state?.from || '/'
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const body = Object.fromEntries(new FormData(event.target))
    setBusy(true)
    setError('')
    try {
      const { data } = await api.post(`/auth/${mode}`, body)
      login(data)
      navigate(from, { replace: true })
    } catch (e) {
      setError(errorText(e))
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="panel mx-auto mt-6 max-w-sm space-y-3">
      <h1 className="font-score text-3xl font-bold">{signup ? 'Create your account' : 'Log in'}</h1>
      {signup && (
        <label className="block">Name
          <input className="field mt-1" name="name" required maxLength={80} autoComplete="name" />
        </label>
      )}
      <label className="block">Email
        <input className="field mt-1" name="email" type="email" required autoComplete="email" />
      </label>
      <label className="block">Password
        <input className="field mt-1" name="password" type="password" required minLength={8} maxLength={128}
          autoComplete={signup ? 'new-password' : 'current-password'} />
      </label>
      {signup && <p className="text-sm text-haze">At least 8 characters.</p>}
      {error && <p role="alert" className="text-ball">{error}</p>}
      <button className="btn w-full" disabled={busy}>
        {busy ? 'Please wait…' : signup ? 'Create account' : 'Log in'}
      </button>
      <p className="text-haze">
        {signup ? 'Already registered? ' : 'New here? '}
        <Link className="text-chalk underline" to={signup ? '/login' : '/signup'} state={{ from }}>
          {signup ? 'Log in' : 'Create an account'}
        </Link>
      </p>
    </form>
  )
}
