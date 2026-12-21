import { useEffect, useMemo, useState } from 'react'
import { places } from './data/places.js'
import PlaceCard from './components/PlaceCard.jsx'
import PlaceDetail from './components/PlaceDetail.jsx'
import './App.css'

const STORAGE_KEY = 'myhome-liked'
const RECOMMENDED = places.slice(0, 3)

function loadLiked() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved) ? saved : []
  } catch {
    return []
  }
}

function App() {
  const [query, setQuery] = useState('')
  const [tab, setTab] = useState('all') // 'all' | 'liked'
  const [selectedId, setSelectedId] = useState(null)
  const [liked, setLiked] = useState(loadLiked)

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(liked))
  }, [liked])

  const toggleLike = (id) =>
    setLiked((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))

  const keyword = query.trim().toLowerCase()
  const results = useMemo(() => {
    const base = tab === 'liked' ? places.filter((p) => liked.includes(p.id)) : places
    if (!keyword) return base
    return base.filter((p) => `${p.name} ${p.region}`.toLowerCase().includes(keyword))
  }, [keyword, tab, liked])

  const selected = places.find((p) => p.id === selectedId)

  const renderList = (items) => (
    <ul className="grid">
      {items.map((p) => (
        <PlaceCard
          key={p.id}
          place={p}
          liked={liked.includes(p.id)}
          onOpen={(place) => setSelectedId(place.id)}
          onToggleLike={toggleLike}
        />
      ))}
    </ul>
  )

  return (
    <div className="app">
      <header>
        <h1>주말 국내 관광지 추천</h1>
        <p className="sub">이번 주말, 어디로 떠날까요?</p>
      </header>

      {selected ? (
        <PlaceDetail
          place={selected}
          liked={liked.includes(selected.id)}
          onBack={() => setSelectedId(null)}
          onToggleLike={toggleLike}
        />
      ) : (
        <main>
          <input
            className="search"
            type="search"
            placeholder="관광지 이름이나 지역을 검색해 보세요 (예: 부산, 한옥)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />

          <div className="tabs" role="tablist">
            <button role="tab" aria-selected={tab === 'all'} className={tab === 'all' ? 'active' : ''} onClick={() => setTab('all')}>
              전체
            </button>
            <button role="tab" aria-selected={tab === 'liked'} className={tab === 'liked' ? 'active' : ''} onClick={() => setTab('liked')}>
              찜한 여행지 ({liked.length})
            </button>
          </div>

          {results.length > 0 ? (
            renderList(results)
          ) : tab === 'liked' && !keyword ? (
            <p className="empty">아직 찜한 여행지가 없어요. 목록에서 ♡를 눌러 보세요.</p>
          ) : (
            <section className="empty-box">
              <p className="empty">검색 결과가 없습니다. 이런 곳은 어떠세요?</p>
              {renderList(RECOMMENDED)}
            </section>
          )}
        </main>
      )}
    </div>
  )
}

export default App
