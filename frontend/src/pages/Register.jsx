import { Link, Navigate, useNavigate } from 'react-router'
import * as api from '../api.js'
import { useToken } from '../auth.jsx'
import CredentialsForm from '../components/CredentialsForm.jsx'

export default function Register() {
  const navigate = useNavigate()
  if (useToken()) return <Navigate to="/projects" replace />

  return (
    <main className="narrow">
      <h1>Register</h1>
      <CredentialsForm
        submitLabel="Register"
        passwordProps={{ autoComplete: 'new-password', minLength: 8, maxLength: 72 }}
        onSubmit={async (email, password) => {
          await api.register(email, password)
          navigate('/login', { state: { registered: true } })
        }}
      />
      <p>Have an account? <Link to="/login">Log in</Link></p>
    </main>
  )
}
