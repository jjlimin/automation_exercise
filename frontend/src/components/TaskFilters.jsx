import { STATUSES } from '../taskStatus.js'

export default function TaskFilters({ filters, onChange }) {
  const field = (key) => ({
    value: filters[key],
    onChange: (event) => onChange({ ...filters, [key]: event.target.value }),
  })

  return (
    <div role="search" className="row">
      <label>
        Search titles
        <input type="search" {...field('search')} />
      </label>
      <label>
        Status
        <select {...field('status')}>
          <option value="">All</option>
          {STATUSES.map(({ value, label }) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </label>
      <label>
        Priority
        <select {...field('priority')}>
          <option value="">All</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>
      </label>
    </div>
  )
}
