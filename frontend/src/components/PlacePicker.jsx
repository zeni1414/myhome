import { useState } from 'react'
import { fetchPlaces } from '../data/tours.js'

export default function PlacePicker({ value, onChange }) {
  const [keyword, setKeyword] = useState('')
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')

  const search = async () => {
    if (!keyword.trim()) return
    try {
      const data = await fetchPlaces({ keyword: keyword.trim(), page: 1 })
      setResults(data.items)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  if (value) {
    return (
      <div className="inline-form">
        <span className="plate static">{value.name || '연결한 여행지'}</span>
        <button type="button" className="link" onClick={() => onChange(null)}>연결 해제</button>
      </div>
    )
  }

  return (
    <div className="picker">
      <div className="inline-form">
        <input
          id="place-search"
          className="field grow"
          placeholder="여행지 이름으로 찾기"
          maxLength={50}
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          onKeyDown={(e) => {
            // 글이 함께 전송되지 않게 막고 검색만 한다.
            if (e.key === 'Enter') {
              e.preventDefault()
              search()
            }
          }}
        />
        <button type="button" className="pill" onClick={search}>찾기</button>
      </div>
      {error && <span className="error" role="alert">{error}</span>}
      {results?.length === 0 && <span className="muted">검색 결과가 없습니다.</span>}
      {results?.length > 0 && (
        <ul>
          {results.map((p) => (
            <li key={p.id}>
              <button type="button" onClick={() => { onChange(p); setResults(null) }}>
                {p.name} <span className="muted">{p.address}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
