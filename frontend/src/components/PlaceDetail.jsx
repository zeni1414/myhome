import { useEffect, useState } from 'react'
import { fetchPlaceDetail } from '../data/tours.js'
import PlaceImage from './PlaceImage.jsx'
import HeartIcon from './HeartIcon.jsx'

export default function PlaceDetail({ place, liked, onBack, onToggleLike, children }) {
  const [attempt, setAttempt] = useState(0)
  const [detail, setDetail] = useState({ attempt: -1, data: null, error: '' })

  useEffect(() => {
    const controller = new AbortController()
    fetchPlaceDetail(place.id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setDetail({ attempt, data, error: '' })
      })
      .catch((error) => {
        if (!controller.signal.aborted) setDetail({ attempt, data: null, error: error.message })
      })
    return () => controller.abort()
  }, [place.id, attempt])

  const loading = detail.attempt !== attempt
  // 상세 응답에 비어 있는 값은 목록에서 받은 값을 그대로 쓴다.
  const image = place.image || detail.data?.image
  const tel = detail.data?.tel || place.tel
  const description = detail.data?.description || place.description

  return (
    <article className="detail">
      <button className="pill back" onClick={onBack}>← 목록으로</button>
      <PlaceImage className="detail-img" src={image} alt={place.name} />
      <div className="detail-head">
        <div>
          <span className="plate static">{place.region}</span>
          <h2>{place.name}</h2>
        </div>
        <button
          className={`like big ${liked ? 'on' : ''}`}
          onClick={() => onToggleLike({ ...place, image, tel })}
          aria-pressed={liked}
        >
          <HeartIcon size={22} />
          {liked ? '찜한 여행지' : '찜하기'}
        </button>
      </div>
      {loading && <p role="status">설명을 불러오는 중…</p>}
      {!loading && detail.error && (
        <div className="notice" role="alert">
          <div>
            <strong>설명을 불러오지 못했습니다</strong>
            <span>{detail.error}</span>
          </div>
          <button className="pill" onClick={() => setAttempt((n) => n + 1)}>다시 시도</button>
        </div>
      )}
      {!loading && description && <p>{description}</p>}
      {(place.category || place.address || tel) && (
        <dl className="info">
          {place.category && (
            <>
              <dt>분류</dt>
              <dd>{place.category}</dd>
            </>
          )}
          {place.address && (
            <>
              <dt>주소</dt>
              <dd>{place.address}</dd>
            </>
          )}
          {tel && (
            <>
              <dt>전화</dt>
              <dd>{tel}</dd>
            </>
          )}
        </dl>
      )}
      {children}
    </article>
  )
}
