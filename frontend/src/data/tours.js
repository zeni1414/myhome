// 여행지 API 호출. TourAPI 데이터 변환은 서버(backend/app/services/places.py)가 한다.
import { request } from './api.js'

export const PAGE_SIZE = 12

export function fetchPlaces({ keyword, page }, signal) {
  const query = new URLSearchParams({ keyword, page, size: PAGE_SIZE })
  return request(`/api/places?${query}`, { signal })
}

// 설명(description)은 목록에 없어 상세를 따로 호출한다.
export function fetchPlaceDetail(id, signal) {
  return request(`/api/places/${encodeURIComponent(id)}`, { signal })
}
