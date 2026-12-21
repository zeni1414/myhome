import { useState } from 'react'

const FALLBACK = '/images/placeholder.svg'

// 이미지가 없거나 불러오지 못하면 기본 이미지로 대체한다.
// 실패한 "주소"를 기억하므로, 같은 컴포넌트에 다른 이미지 주소가 들어오면 다시 시도한다.
export default function PlaceImage({ src, alt, className }) {
  const [failedSrc, setFailedSrc] = useState(null)
  const url = !src || failedSrc === src ? FALLBACK : src
  return (
    <img
      className={className}
      src={url}
      alt={alt}
      loading="lazy"
      onError={() => setFailedSrc(src)}
    />
  )
}
