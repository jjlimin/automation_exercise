import { useState } from 'react'
import { Link } from 'react-router'
import * as api from '../api.js'
import { ErrorMessage, Loading, LoadError } from '../components/states.jsx'
import { useAction, useLoad } from '../hooks.js'

export default function Projects() {
  const { data: projects, loading, error, reload } = useLoad(api.listProjects)
  const [name, setName] = useState('')
  const creating = useAction()
  const deleting = useAction()

  function handleCreate(event) {
    event.preventDefault()
    creating.run(async () => {
      await api.createProject(name)
      setName('')
      await reload()
    })
  }

  function handleDelete(project) {
    if (!window.confirm(`Delete project "${project.name}" and all its tasks?`)) return
    deleting.run(async () => {
      await api.deleteProject(project.id)
      await reload()
    })
  }

  return (
    <main>
      <h1>Projects</h1>
      <form onSubmit={handleCreate} className="stack">
        <label>
          Project name
          <input
            required
            maxLength={100}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <ErrorMessage message={creating.error} />
        <button type="submit" disabled={creating.busy}>Add project</button>
      </form>
      <ErrorMessage message={deleting.error} />
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !projects && <Loading />}
      {projects?.length === 0 && <p>No projects yet.</p>}
      {projects?.length > 0 && (
        <ul className="list" aria-label="Projects">
          {projects.map((project) => (
            <li key={project.id} className="card row">
              <Link to={`/projects/${project.id}`}>{project.name}</Link>
              <button
                type="button"
                disabled={deleting.busy}
                aria-label={`Delete ${project.name}`}
                onClick={() => handleDelete(project)}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
