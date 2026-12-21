// 샘플 데이터 (실제 공공데이터 API 연동 전까지 사용)
// - 불국사: image 없음 / 죽녹원: 존재하지 않는 이미지 경로 → 기본 이미지 대체 동작 확인용
export const places = [
  { id: 1, name: '경복궁', region: '서울', image: '/images/gyeongbokgung.svg', description: '조선 왕조의 법궁. 근정전과 경회루, 한복 체험으로 당일 코스에 좋습니다.' },
  { id: 2, name: '북촌 한옥마을', region: '서울', image: '/images/bukchon.svg', description: '전통 한옥이 모여 있는 골목. 카페와 공방을 천천히 걷기 좋습니다.' },
  { id: 3, name: '남산서울타워', region: '서울', image: '/images/namsan.svg', description: '서울 야경 명소. 케이블카나 산책로로 올라가 도시 전경을 볼 수 있습니다.' },
  { id: 4, name: '남이섬', region: '강원 춘천', image: '/images/nami.svg', description: '메타세쿼이아 길로 유명한 섬. 서울에서 1시간대로 갈 수 있는 당일치기 코스입니다.' },
  { id: 5, name: '설악산 국립공원', region: '강원 속초', image: '/images/seoraksan.svg', description: '케이블카로 권금성에 올라 설악의 능선을 감상할 수 있습니다.' },
  { id: 6, name: '강릉 안목해변', region: '강원 강릉', image: '/images/gangneung.svg', description: '바다를 보며 커피를 즐기는 카페거리. 1박 2일 바다 여행에 알맞습니다.' },
  { id: 7, name: '해운대 해수욕장', region: '부산', image: '/images/haeundae.svg', description: '국내 대표 해수욕장. 해변 산책과 근처 맛집 탐방을 함께 즐길 수 있습니다.' },
  { id: 8, name: '감천문화마을', region: '부산', image: '/images/gamcheon.svg', description: '알록달록한 집들이 산비탈에 이어진 마을. 사진 명소로 인기입니다.' },
  { id: 9, name: '전주 한옥마을', region: '전북 전주', image: '/images/jeonju.svg', description: '한옥 골목과 전통 먹거리를 즐기는 대표 여행지입니다.' },
  { id: 10, name: '성산일출봉', region: '제주', image: '/images/seongsan.svg', description: '유네스코 세계자연유산. 정상에서 보는 일출과 바다 풍경이 대표적입니다.' },
  { id: 11, name: '불국사', region: '경북 경주', image: null, description: '신라 불교 문화를 대표하는 사찰. 석굴암과 함께 둘러보는 코스가 일반적입니다.' },
  { id: 12, name: '죽녹원', region: '전남 담양', image: '/images/missing.svg', description: '울창한 대나무 숲길을 걷는 산책 명소. 가볍게 걷는 주말 코스입니다.' },
]
