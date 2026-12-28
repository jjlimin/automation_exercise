// Holds the login token and tells subscribers when it changes.
const KEY = 'token'
const listeners = new Set()

const notify = () => listeners.forEach((listener) => listener())

export const getToken = () => localStorage.getItem(KEY)

export function setToken(token) {
  localStorage.setItem(KEY, token)
  notify()
}

export function clearToken() {
  localStorage.removeItem(KEY)
  notify()
}

export function subscribe(listener) {
  listeners.add(listener)
  // Fires when another browser tab logs in or out.
  window.addEventListener('storage', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', listener)
  }
}
