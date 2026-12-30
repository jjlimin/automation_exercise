import { clearToken, getToken } from './session.js'

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function errorMessage(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(({ loc, msg }) => `${loc.at(-1)}: ${msg}`).join('. ')
  }
  return 'Something went wrong.'
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const token = auth ? getToken() : null
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(BASE_URL + path, {
      method,
      headers,
      body: body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach the server.', 0)
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (response.ok) return data
  // Skip if the user has logged in again since this request started.
  if (response.status === 401 && auth && token === getToken()) clearToken()
  throw new ApiError(errorMessage(data?.detail), response.status)
}

export const register = (email, password) =>
  request('/auth/register', { method: 'POST', body: { email, password }, auth: false })

export const login = (email, password) =>
  request('/auth/login', { method: 'POST', body: { email, password }, auth: false })

export const listProjects = () => request('/projects')

export const getProject = (id) => request(`/projects/${encodeURIComponent(id)}`)

export const createProject = (name) => request('/projects', { method: 'POST', body: { name } })

export const deleteProject = (id) => request(`/projects/${id}`, { method: 'DELETE' })

export function listTasks(projectId, filters = {}) {
  const used = Object.entries(filters).filter(([, value]) => value)
  const query = new URLSearchParams(used).toString()
  return request(`/projects/${projectId}/tasks${query && `?${query}`}`)
}

export const createTask = (projectId, task) =>
  request(`/projects/${projectId}/tasks`, { method: 'POST', body: task })

export const updateTask = (id, changes) =>
  request(`/tasks/${id}`, { method: 'PATCH', body: changes })

export const deleteTask = (id) => request(`/tasks/${id}`, { method: 'DELETE' })
