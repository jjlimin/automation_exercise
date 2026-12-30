import { useSyncExternalStore } from 'react'
import { Navigate, Outlet } from 'react-router'
import { clearToken, getToken, subscribe } from './session.js'

export const useToken = () => useSyncExternalStore(subscribe, getToken)

export function RequireAuth() {
  const token = useToken()
  if (!token) return <Navigate to="/login" replace />
  return (
    <>
      <header className="topbar">
        <strong>Task Tracker</strong>
        <button type="button" onClick={clearToken}>Log out</button>
      </header>
      {/* A different token means a different login, so start pages afresh. */}
      <Outlet key={token} />
    </>
  )
}
