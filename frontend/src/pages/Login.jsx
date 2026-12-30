import { Link, Navigate, useLocation } from 'react-router'
import * as api from '../api.js'
import { useToken } from '../auth.jsx'
import CredentialsForm from '../components/CredentialsForm.jsx'
import { setToken } from '../session.js'

export default function Login() {
  const { state } = useLocation()
  // Storing the token re-renders this page, which then leaves for the projects.
  if (useToken()) return <Navigate to="/projects" replace />

  return (
    <main className="narrow">
      <h1>Log in</h1>
      {state?.registered && <p role="status">Account created. You can log in now.</p>}
      <CredentialsForm
        submitLabel="Log in"
        passwordProps={{ autoComplete: 'current-password' }}
        onSubmit={async (email, password) => {
          const { access_token } = await api.login(email, password)
          setToken(access_token)
        }}
      />
      <p>No account? <Link to="/register">Register</Link></p>
    </main>
  )
}
