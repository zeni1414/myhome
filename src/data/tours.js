// FastAPI 백엔드 호출. TourAPI 데이터 변환은 서버(backend/app/services/places.py)가 한다.

export const PAGE_SIZE = 12

// 로컬에서는 비워 두고 Vite의 /api 프록시를 쓴다. 배포에서는 백엔드 주소를 넣는다.
const API_URL = import.meta.env.VITE_API_URL ?? ''

async function getJson(path, signal) {
  const res = await fetch(`${API_URL}${path}`, { signal })
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) throw new Error(data?.error || `요청에 실패했습니다. (HTTP ${res.status})`)
  return data
}

export function fetchPlaces({ keyword, page }, signal) {
  const query = new URLSearchParams({ keyword, page, size: PAGE_SIZE })
  return getJson(`/api/places?${query}`, signal)
}

// 설명(description)은 목록에 없어 상세를 따로 호출한다.
export function fetchPlaceDetail(id, signal) {
  return getJson(`/api/places/${encodeURIComponent(id)}`, signal)
}
