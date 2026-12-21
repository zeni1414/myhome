import PlaceImage from './PlaceImage.jsx'

export default function PlaceDetail({ place, liked, onBack, onToggleLike }) {
  return (
    <article className="detail">
      <button className="back" onClick={onBack}>← 목록으로</button>
      <PlaceImage className="detail-img" src={place.image} alt={place.name} />
      <div className="detail-head">
        <div>
          <span className="region">{place.region}</span>
          <h2>{place.name}</h2>
        </div>
        <button
          className={`like big ${liked ? 'on' : ''}`}
          onClick={() => onToggleLike(place.id)}
          aria-pressed={liked}
        >
          {liked ? '♥ 찜함' : '♡ 찜하기'}
        </button>
      </div>
      <p>{place.description}</p>
    </article>
  )
}
