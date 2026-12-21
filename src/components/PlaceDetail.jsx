import PlaceImage from './PlaceImage.jsx'
import HeartIcon from './HeartIcon.jsx'

export default function PlaceDetail({ place, liked, onBack, onToggleLike }) {
  return (
    <article className="detail">
      <button className="pill back" onClick={onBack}>← 목록으로</button>
      <PlaceImage className="detail-img" src={place.image} alt={place.name} />
      <div className="detail-head">
        <div>
          <span className="plate static">{place.region}</span>
          <h2>{place.name}</h2>
        </div>
        <button
          className={`like big ${liked ? 'on' : ''}`}
          onClick={() => onToggleLike(place.id)}
          aria-pressed={liked}
        >
          <HeartIcon size={22} />
          {liked ? '찜한 여행지' : '찜하기'}
        </button>
      </div>
      {place.description && <p>{place.description}</p>}
      {(place.category || place.address || place.tel) && (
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
          {place.tel && (
            <>
              <dt>전화</dt>
              <dd>{place.tel}</dd>
            </>
          )}
        </dl>
      )}
    </article>
  )
}
