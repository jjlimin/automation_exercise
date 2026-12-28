import { useCallback, useEffect, useRef, useState } from 'react'

// Loads data and ignores responses that a newer request has replaced.
// `load` must keep the same identity until its inputs change.
export function useLoad(load) {
  const [state, setState] = useState({ loading: true })
  const latest = useRef(0)

  const reload = useCallback(async () => {
    const id = ++latest.current
    setState(({ data }) => ({ data, loading: true }))
    try {
      const data = await load()
      if (id === latest.current) setState({ data, loading: false })
    } catch (error) {
      if (id === latest.current) setState({ error: error.message, loading: false })
    }
  }, [load])

  useEffect(() => {
    reload()
    return () => {
      latest.current++
    }
  }, [reload])

  return { ...state, reload }
}

// Runs a user action while tracking whether it is busy or failed.
export function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (caught) {
      setError(caught.message)
    } finally {
      setBusy(false)
    }
  }

  return { busy, error, run }
}
