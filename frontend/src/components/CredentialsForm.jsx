import { useState } from 'react'
import { useAction } from '../hooks.js'
import { ErrorMessage } from './states.jsx'

export default function CredentialsForm({ submitLabel, passwordProps, onSubmit }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { busy, error, run } = useAction()

  function handleSubmit(event) {
    event.preventDefault()
    run(() => onSubmit(email, password))
  }

  return (
    <form onSubmit={handleSubmit} className="stack">
      <label>
        Email
        <input
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </label>
      <label>
        Password
        <input
          type="password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          {...passwordProps}
        />
      </label>
      <ErrorMessage message={error} />
      <button type="submit" disabled={busy}>{submitLabel}</button>
    </form>
  )
}
