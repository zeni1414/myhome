import raw from './mockTours.json'

// TourAPI(KorService2) 지역 코드 → 지역 이름
const AREA_NAMES = {
  1: '서울', 2: '인천', 3: '대구', 4: '대전', 5: '광주', 6: '부산', 7: '울산', 8: '세종',
  31: '경기', 32: '강원', 33: '충북', 34: '충남', 35: '경북', 36: '경남', 37: '전북', 38: '전남', 39: '제주',
}

// TourAPI 콘텐츠 유형 코드 → 이름
export const TYPE_NAMES = { 12: '관광지', 14: '문화시설', 15: '축제공연행사', 39: '음식점' }

const clean = (value) => (typeof value === 'string' ? value.trim() : '')

const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&nbsp;': ' ' }

// 설명 글에 섞여 올 수 있는 HTML을 일반 글로 바꾼다. 줄바꿈 태그는 줄바꿈으로 남긴다.
export function cleanText(value) {
  return clean(value)
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<[^>]*>/g, '')
    .replace(/&(?:amp|lt|gt|quot|#39|nbsp);/g, (m) => ENTITIES[m])
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

// 이미지 주소가 http://로 오면 https 사이트에서 막히므로 https://로 바꾼다.
export function secureUrl(value) {
  return clean(value).replace(/^http:\/\//i, 'https://')
}

// API 응답 한 건을 화면에서 쓰는 모양으로 바꾼다. 값이 비어 있어도 안전하게 처리한다.
export function normalizeTour(item) {
  const areacode = clean(item.areacode)
  return {
    id: clean(item.contentid),
    name: clean(item.title) || '이름 없는 여행지',
    region: AREA_NAMES[Number(areacode)] || '지역 정보 없음',
    category: TYPE_NAMES[Number(clean(item.contenttypeid))] || '',
    address: clean(item.addr1),
    tel: clean(item.tel),
    image: secureUrl(item.firstimage),
    description: cleanText(item.overview),
  }
}

export const places = (raw.items ?? []).map(normalizeTour).filter((p) => p.id)
