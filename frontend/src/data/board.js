export const CATEGORIES = { review: '후기', question: '질문', recommend: '추천', free: '자유' }
export const REASONS = { ad: '광고', abuse: '욕설', privacy: '개인정보', etc: '기타' }

export function formatDate(value) {
  return new Date(value).toLocaleString('ko-KR', {
    year: '2-digit', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
  })
}
