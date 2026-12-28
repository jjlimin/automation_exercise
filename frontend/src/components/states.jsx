export const Loading = () => <p role="status">Loading…</p>

export const ErrorMessage = ({ message }) =>
  message ? <p role="alert" className="error">{message}</p> : null

export const LoadError = ({ message, onRetry }) => (
  <div>
    <ErrorMessage message={message} />
    <button type="button" onClick={onRetry}>Retry</button>
  </div>
)
