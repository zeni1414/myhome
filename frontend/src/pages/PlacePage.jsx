import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import PlaceDetail from '../components/PlaceDetail.jsx'
import PostRows from '../components/PostRows.jsx'
import { request } from '../data/api.js'
import { fetchPlaceDetail } from '../data/tours.js'
import { useLoad } from '../data/useLoad.js'

export default function PlacePage({ likedIds, toggleLike }) {
  const { id } = useParams()
  const { state, key } = useLocation()
  const navigate = useNavigate()
  const fromList = state?.place?.id === id ? state.place : null
  // 주소로 바로 들어오면 상세 API에서 이름·주소까지 받는다.
  const direct = useLoad((signal) => (fromList ? Promise.resolve(fromList) : fetchPlaceDetail(id, signal)), id)
  const posts = useLoad((signal) => request(`/api/posts?place_id=${encodeURIComponent(id)}&size=3`, { signal }), id)
  const place = fromList || direct.data
  const back = () => (key === 'default' ? navigate('/') : navigate(-1))

  if (!place) {
    return (
      <main className="narrow">
        {direct.error ? (
          <div className="notice" role="alert">
            <div>
              <strong>여행지를 불러오지 못했습니다</strong>
              <span>{direct.error.message}</span>
            </div>
            <button className="pill" onClick={direct.reload}>다시 시도</button>
          </div>
        ) : (
          <p role="status">불러오는 중…</p>
        )}
      </main>
    )
  }

  return (
    <main className="detail-wrap">
      <PlaceDetail key={place.id} place={place} liked={likedIds.has(place.id)} onBack={back} onToggleLike={toggleLike}>
        <section className="stories">
          <div className="section-head">
            <h3>이 여행지의 이야기</h3>
            <Link className="pill" to={`/board/new?place=${place.id}`}>글쓰기</Link>
          </div>
          {posts.error && <p>{posts.error.message}</p>}
          {posts.data?.total === 0 && <p className="muted">아직 올라온 글이 없어요.</p>}
          {posts.data && <PostRows posts={posts.data.items} />}
          {posts.data?.total > 3 && <Link to={`/board?place=${place.id}`}>글 {posts.data.total}개 모두 보기</Link>}
        </section>
      </PlaceDetail>
    </main>
  )
}
