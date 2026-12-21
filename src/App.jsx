import { useEffect, useMemo, useState } from 'react'
import { places } from './data/tours.js'
import PlaceCard from './components/PlaceCard.jsx'
import PlaceDetail from './components/PlaceDetail.jsx'
import './App.css'

// 찜 목록은 TourAPI의 contentid(문자열)로 저장한다. 옛 형식(숫자 id)과 섞이지 않게 키를 새로 만들었다.
const STORAGE_KEY = 'myhome-liked-v2'
const VALID_IDS = new Set(places.map((p) => p.id))
const RECOMMENDED = places.slice(0, 3)

function loadLiked() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved) ? saved.filter((id) => VALID_IDS.has(id)) : []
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
    return base.filter((p) => `${p.name} ${p.region} ${p.address}`.toLowerCase().includes(keyword))
  }, [keyword, tab, liked])

  const selected = places.find((p) => p.id === selectedId)
  const likedEmpty = tab === 'liked' && !keyword && results.length === 0
  const noResult = results.length === 0 && !likedEmpty
  const shown = noResult ? RECOMMENDED : results

  const summary = noResult
    ? '검색 결과 0곳'
    : keyword
      ? `검색 결과 ${results.length}곳`
      : `${results.length}곳의 여행지`

  return (
    <div className="app">
      <header className="topbar">
        <div className="inner">
          <div className="brand">주말 국내 관광지</div>
          <span className="topbar-note">샘플 여행지 {places.length}곳을 담았어요. 공공데이터 연동은 다음 단계에서 해요.</span>
        </div>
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
          <section className="hero">
            <div className="inner">
              <div className="sign-panel">
                <div className="sign-panel-inner">
                  <h1>이번 주말, 어디로 떠날까요?</h1>
                  <label className="sr-only" htmlFor="q">관광지 이름이나 지역 검색</label>
                  <input
                    id="q"
                    className="search"
                    type="search"
                    placeholder="관광지 이름이나 지역을 검색해 보세요 (예: 부산, 한옥)"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                </div>
              </div>
            </div>
          </section>

          <section className="inner content">
            <div className="toolbar">
              <div className="tabs" role="tablist">
                <button role="tab" aria-selected={tab === 'all'} className={tab === 'all' ? 'active' : ''} onClick={() => setTab('all')}>
                  전체 {places.length}
                </button>
                <button role="tab" aria-selected={tab === 'liked'} className={tab === 'liked' ? 'active' : ''} onClick={() => setTab('liked')}>
                  찜한 여행지 {liked.length}
                </button>
              </div>
              <span className="summary">{summary}</span>
            </div>

            {noResult && (
              <>
                <div className="notice">
                  <div>
                    <strong>검색 결과가 없습니다</strong>
                    <span>다른 지역이나 이름으로 다시 검색하거나, 아래 추천 여행지를 둘러보세요.</span>
                  </div>
                  <button className="pill" onClick={() => setQuery('')}>검색어 지우기</button>
                </div>
                <h2 className="recommend-title">이런 곳은 어떠세요?</h2>
              </>
            )}

            {likedEmpty && (
              <div className="notice dashed">
                <strong>아직 찜한 여행지가 없어요</strong>
                <span>목록에서 하트를 누르면 여기에 모아 볼 수 있어요.</span>
              </div>
            )}

            <ul className="grid">
              {shown.map((p) => (
                <PlaceCard
                  key={p.id}
                  place={p}
                  liked={liked.includes(p.id)}
                  onOpen={(place) => setSelectedId(place.id)}
                  onToggleLike={toggleLike}
                />
              ))}
            </ul>
          </section>
        </main>
      )}

      <footer className="footer">
        <div className="inner">여행지 정보는 직접 만든 샘플 데이터입니다. 찜 목록은 이 브라우저에만 저장됩니다.</div>
      </footer>
    </div>
  )
}

export default App
