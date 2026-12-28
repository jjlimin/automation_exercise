export const STATUSES = [
  { value: 'todo', label: 'To do' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'done', label: 'Done' },
]

// Mirrors ALLOWED_MOVES in backend/app/rules.py.
const MOVES = {
  todo: [{ to: 'in_progress', label: 'Start' }],
  in_progress: [
    { to: 'done', label: 'Complete' },
    { to: 'todo', label: 'Move back' },
  ],
  done: [{ to: 'in_progress', label: 'Reopen' }],
}

export const movesFrom = (status) => MOVES[status]
