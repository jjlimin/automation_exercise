import { useState } from 'react'
import * as api from '../api.js'
import { useAction } from '../hooks.js'
import { movesFrom } from '../taskStatus.js'
import { ErrorMessage } from './states.jsx'
import TaskForm from './TaskForm.jsx'

export default function TaskItem({ task, onChanged }) {
  const [editing, setEditing] = useState(false)
  const { busy, error, run } = useAction()

  if (editing) {
    return (
      <li className="card">
        <TaskForm
          name={`Edit ${task.title}`}
          task={task}
          submitLabel="Save changes"
          onCancel={() => setEditing(false)}
          onSubmit={async (values) => {
            await api.updateTask(task.id, values)
            await onChanged()
            setEditing(false)
          }}
        />
      </li>
    )
  }

  const move = (status) =>
    run(async () => {
      await api.updateTask(task.id, { status })
      await onChanged()
    })

  function remove() {
    if (!window.confirm(`Delete task "${task.title}"?`)) return
    run(async () => {
      await api.deleteTask(task.id)
      await onChanged()
    })
  }

  return (
    <li className="card">
      <h3>{task.title}</h3>
      {task.description && <p className="description">{task.description}</p>}
      <p className="muted">Priority: {task.priority}</p>
      {task.due_date && <p className="muted">Due: {task.due_date}</p>}
      <ErrorMessage message={error} />
      <div className="row">
        {movesFrom(task.status).map(({ to, label }) => (
          <button
            key={to}
            type="button"
            disabled={busy}
            aria-label={`${label} ${task.title}`}
            onClick={() => move(to)}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          disabled={busy}
          aria-label={`Edit ${task.title}`}
          onClick={() => setEditing(true)}
        >
          Edit
        </button>
        <button
          type="button"
          disabled={busy}
          aria-label={`Delete ${task.title}`}
          onClick={remove}
        >
          Delete
        </button>
      </div>
    </li>
  )
}
