import PlaceImage from './PlaceImage.jsx'

export default function PlaceCard({ place, liked, onOpen, onToggleLike }) {
  return (
    <li className="card">
      <button className="card-main" onClick={() => onOpen(place)} aria-label={`${place.name} 상세보기`}>
        <PlaceImage className="card-img" src={place.image} alt={place.name} />
        <div className="card-body">
          <span className="region">{place.region}</span>
          <h3>{place.name}</h3>
        </div>
      </button>
      <button
        className={`like ${liked ? 'on' : ''}`}
        onClick={() => onToggleLike(place.id)}
        aria-pressed={liked}
        aria-label={liked ? `${place.name} 찜 해제` : `${place.name} 찜하기`}
      >
        {liked ? '♥' : '♡'}
      </button>
    </li>
  )
}
