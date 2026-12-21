import PlaceImage from './PlaceImage.jsx'
import HeartIcon from './HeartIcon.jsx'

export default function PlaceCard({ place, liked, onOpen, onToggleLike }) {
  return (
    <li className="card">
      <button className="card-main" onClick={() => onOpen(place)} aria-label={`${place.name} 상세보기`}>
        <div className="card-media">
          <PlaceImage className="card-img" src={place.image} alt={place.name} />
          <span className="plate">{place.region}</span>
        </div>
        <div className="card-body">
          <h3>{place.name}</h3>
        </div>
      </button>
      <button
        className={`like ${liked ? 'on' : ''}`}
        onClick={() => onToggleLike(place.id)}
        aria-pressed={liked}
        aria-label={liked ? `${place.name} 찜 해제` : `${place.name} 찜하기`}
      >
        <HeartIcon />
      </button>
    </li>
  )
}
