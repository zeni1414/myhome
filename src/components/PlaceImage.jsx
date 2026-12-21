import { useState } from 'react'

const FALLBACK = '/images/placeholder.svg'

// 이미지가 없거나 불러오지 못하면 기본 이미지로 대체
export default function PlaceImage({ src, alt, className }) {
  const [failed, setFailed] = useState(false)
  const url = !src || failed ? FALLBACK : src
  return (
    <img
      className={className}
      src={url}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
    />
  )
}
