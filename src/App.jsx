import { useEffect, useState } from 'react'
import { usePlaces } from './data/usePlaces.js'
import PlaceCard from './components/PlaceCard.jsx'
import PlaceDetail from './components/PlaceDetail.jsx'
import './App.css'

// 목록을 나눠 불러오므로 찜은 id가 아니라 여행지 정보째 저장한다.
const STORAGE_KEY = 'myhome-liked-v3'

function loadLiked() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved) ? saved.filter((p) => p?.id && p.name) : []
  } catch {
    return []
  }
}

function App() {
  const [query, setQuery] = useState('')
  const [tab, setTab] = useState('all') // 'all' | 'liked'
  const [selected, setSelected] = useState(null)
  const [liked, setLiked] = useState(loadLiked)
  const list = usePlaces(query)

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(liked))
  }, [liked])

  const likedIds = new Set(liked.map((p) => p.id))
  const toggleLike = (id) => {
    const place = [selected, ...list.items, ...list.recommended, ...liked].find((p) => p?.id === id)
    setLiked((prev) => (prev.some((p) => p.id === id) ? prev.filter((p) => p.id !== id) : [...prev, place]))
  }

  const keyword = query.trim().toLowerCase()
  const isAll = tab === 'all'
  const likedResults = keyword
    ? liked.filter((p) => `${p.name} ${p.region} ${p.address}`.toLowerCase().includes(keyword))
    : liked
  const results = isAll ? list.items : likedResults

  const loading = isAll && list.loading
  const failed = isAll && !loading && list.error !== ''
  const likedEmpty = !isAll && !keyword && results.length === 0
  const noResult = !loading && !failed && !likedEmpty && results.length === 0
  const shown = noResult ? list.recommended : results

  const summary = loading && results.length === 0
    ? '불러오는 중…'
    : failed && results.length === 0
      ? ''
      : noResult
        ? '검색 결과 0곳'
        : keyword
          ? `검색 결과 ${isAll ? list.total.toLocaleString() : results.length}곳`
          : `${isAll ? list.total.toLocaleString() : results.length}곳의 여행지`

  return (
    <div className="app">
      <header className="topbar">
        <div className="inner">
          <div className="brand">주말 국내 관광지</div>
          <span className="topbar-note">한국관광공사 TourAPI의 여행 정보를 보여 드려요.</span>
        </div>
      </header>

      {selected ? (
        <PlaceDetail
          key={selected.id}
          place={selected}
          liked={likedIds.has(selected.id)}
          onBack={() => setSelected(null)}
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
                <button role="tab" aria-selected={isAll} className={isAll ? 'active' : ''} onClick={() => setTab('all')}>
                  전체
                </button>
                <button role="tab" aria-selected={!isAll} className={isAll ? '' : 'active'} onClick={() => setTab('liked')}>
                  찜한 여행지 {liked.length}
                </button>
              </div>
              <span className="summary" role="status">{summary}</span>
            </div>

            {noResult && (
              <>
                <div className="notice">
                  <div>
                    <strong>검색 결과가 없습니다</strong>
                    <span>다른 지역이나 이름으로 다시 검색해 보세요.</span>
                  </div>
                  <button className="pill" onClick={() => setQuery('')}>검색어 지우기</button>
                </div>
                {shown.length > 0 && <h2 className="recommend-title">이런 곳은 어떠세요?</h2>}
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
                  liked={likedIds.has(p.id)}
                  onOpen={setSelected}
                  onToggleLike={toggleLike}
                />
              ))}
            </ul>

            {failed && (
              <div className="notice" role="alert">
                <div>
                  <strong>여행지를 불러오지 못했습니다</strong>
                  <span>{list.error}</span>
                </div>
                <button className="pill" onClick={list.retry}>다시 시도</button>
              </div>
            )}

            {isAll && list.hasMore && !failed && (
              <button className="pill more" onClick={list.loadMore} disabled={list.loading}>
                {list.loading ? '불러오는 중…' : '더 보기'}
              </button>
            )}
          </section>
        </main>
      )}

      <footer className="footer">
        <div className="inner">여행지 정보·사진 제공: 한국관광공사. 찜 목록은 이 브라우저에만 저장됩니다.</div>
      </footer>
    </div>
  )
}

export default App
