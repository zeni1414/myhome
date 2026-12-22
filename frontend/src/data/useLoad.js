import { useEffect, useState } from 'react'

// key가 바뀌거나 reload()를 부르면 다시 불러온다. 다시 불러오는 동안에는 이전 데이터를 보여 준다.
export function useLoad(load, key) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ key: null, attempt: -1, data: null, error: null })

  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setResult({ key, attempt, data, error: null })
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ key, attempt, data: null, error })
      })
    return () => controller.abort()
    // load는 렌더마다 새로 만들어지므로 key로만 다시 실행한다.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, attempt])

  const same = result.key === key
  return {
    data: same ? result.data : null,
    error: same && result.attempt === attempt ? result.error : null,
    loading: !same || result.attempt !== attempt,
    reload: () => setAttempt((n) => n + 1),
  }
}
