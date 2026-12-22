import { useEffect, useState } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { usePlaces } from './data/usePlaces.js'
import HomePage from './pages/HomePage.jsx'
import PlacePage from './pages/PlacePage.jsx'
import BoardPage from './pages/BoardPage.jsx'
import PostPage from './pages/PostPage.jsx'
import PostFormPage from './pages/PostFormPage.jsx'
import AdminPage from './pages/AdminPage.jsx'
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
  // 상세에 다녀와도 검색 상태가 남도록 여기에서 들고 있는다.
  const [query, setQuery] = useState('')
  const [tab, setTab] = useState('all') // 'all' | 'liked'
  const [liked, setLiked] = useState(loadLiked)
  const list = usePlaces(query)
  const { pathname } = useLocation()

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(liked))
  }, [liked])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  const likedIds = new Set(liked.map((p) => p.id))
  const toggleLike = (place) =>
    setLiked((prev) => (prev.some((p) => p.id === place.id) ? prev.filter((p) => p.id !== place.id) : [...prev, place]))
  const likes = { liked, likedIds, toggleLike }

  const inPlaces = pathname === '/' || pathname.startsWith('/places')

  return (
    <div className="app">
      <header className="topbar">
        <div className="inner">
          <Link to="/" className="brand">주말 국내 관광지</Link>
          <nav className="menu" aria-label="주 메뉴">
            <Link to="/" className={inPlaces ? 'active' : ''}>여행지</Link>
            <NavLink to="/board">게시판</NavLink>
          </nav>
        </div>
      </header>

      <Routes>
        <Route path="/" element={<HomePage query={query} setQuery={setQuery} tab={tab} setTab={setTab} list={list} {...likes} />} />
        <Route path="/places/:id" element={<PlacePage {...likes} />} />
        <Route path="/board" element={<BoardPage />} />
        <Route path="/board/new" element={<PostFormPage key="new" />} />
        <Route path="/board/:id" element={<PostPage />} />
        <Route path="/board/:id/edit" element={<PostFormPage key="edit" />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route
          path="*"
          element={
            <main className="narrow">
              <div className="notice">
                <strong>없는 페이지입니다</strong>
                <Link to="/" className="pill">처음으로</Link>
              </div>
            </main>
          }
        />
      </Routes>

      <footer className="footer">
        <div className="inner">여행지 정보·사진 제공: 한국관광공사. 찜 목록은 이 브라우저에만 저장됩니다.</div>
      </footer>
    </div>
  )
}

export default App
