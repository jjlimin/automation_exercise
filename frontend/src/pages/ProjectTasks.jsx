import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router'
import * as api from '../api.js'
import { Loading, LoadError } from '../components/states.jsx'
import TaskFilters from '../components/TaskFilters.jsx'
import TaskForm from '../components/TaskForm.jsx'
import TaskItem from '../components/TaskItem.jsx'
import { useLoad } from '../hooks.js'
import { STATUSES } from '../taskStatus.js'

const NO_FILTERS = { search: '', status: '', priority: '' }

function TaskBoard({ projectId }) {
  const [filters, setFilters] = useState(NO_FILTERS)
  const load = useCallback(() => api.listTasks(projectId, filters), [projectId, filters])
  const { data: tasks, loading, error, reload } = useLoad(load)
  const filtered = Object.values(filters).some(Boolean)

  return (
    <>
      <h2>New task</h2>
      <TaskForm
        name="New task"
        submitLabel="Add task"
        onSubmit={async (values) => {
          await api.createTask(projectId, values)
          await reload()
        }}
      />
      <h2>Tasks</h2>
      <TaskFilters filters={filters} onChange={setFilters} />
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !tasks && <Loading />}
      {tasks?.length === 0 && (
        <p>{filtered ? 'No tasks match these filters.' : 'No tasks yet.'}</p>
      )}
      {tasks?.length > 0 && (
        <div className="board" aria-busy={loading}>
          {STATUSES.map(({ value, label }) => (
            <section key={value} aria-label={label}>
              <h2>{label}</h2>
              <ul className="list">
                {tasks
                  .filter((task) => task.status === value)
                  .map((task) => (
                    <TaskItem key={task.id} task={task} onChanged={reload} />
                  ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </>
  )
}

export default function ProjectTasks() {
  const { projectId } = useParams()
  const load = useCallback(() => api.getProject(projectId), [projectId])
  const { data: project, loading, error, reload } = useLoad(load)

  return (
    <main>
      <p><Link to="/projects">All projects</Link></p>
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !project && <Loading />}
      {project && (
        <>
          <h1>{project.name}</h1>
          <TaskBoard key={project.id} projectId={project.id} />
        </>
      )}
    </main>
  )
}
