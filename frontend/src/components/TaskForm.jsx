import { useState } from 'react'
import { useAction } from '../hooks.js'
import { ErrorMessage } from './states.jsx'

const EMPTY = { title: '', description: '', priority: 'medium', due_date: '' }

export default function TaskForm({ name, task, submitLabel, onSubmit, onCancel }) {
  const [values, setValues] = useState(() =>
    task
      ? {
          title: task.title,
          description: task.description,
          priority: task.priority,
          due_date: task.due_date ?? '',
        }
      : EMPTY,
  )
  const { busy, error, run } = useAction()

  const field = (key) => ({
    value: values[key],
    onChange: (event) => setValues({ ...values, [key]: event.target.value }),
  })

  function handleSubmit(event) {
    event.preventDefault()
    run(async () => {
      await onSubmit({ ...values, due_date: values.due_date || null })
      if (!task) setValues(EMPTY)
    })
  }

  return (
    <form aria-label={name} onSubmit={handleSubmit} className="stack">
      <label>
        Title
        <input required maxLength={200} {...field('title')} />
      </label>
      <label>
        Description
        <textarea rows={2} maxLength={2000} {...field('description')} />
      </label>
      <label>
        Priority
        <select {...field('priority')}>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>
      </label>
      <label>
        Due date
        <input type="date" {...field('due_date')} />
      </label>
      <ErrorMessage message={error} />
      <div className="row">
        <button type="submit" disabled={busy}>{submitLabel}</button>
        {onCancel && <button type="button" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  )
}
