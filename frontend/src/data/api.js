// FastAPI 백엔드 호출 공통 코드.
// 로컬에서는 VITE_API_URL을 비워 두고 Vite의 /api 프록시를 쓴다.
const API_URL = import.meta.env.VITE_API_URL ?? ''

export async function request(path, { method = 'GET', json, form, token, signal } = {}) {
  const headers = {}
  if (json) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`${API_URL}${path}`, { method, headers, signal, body: json ? JSON.stringify(json) : form })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('서버에 연결하지 못했습니다.', { cause: error })
  }
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) {
    const error = new Error(data?.error || `요청에 실패했습니다. (HTTP ${res.status})`)
    error.status = res.status
    throw error
  }
  return data
}

// 백엔드 기준 상대 주소로 온 사진은 API 주소를 붙인다.
export const fileUrl = (url) => (url.startsWith('/') ? `${API_URL}${url}` : url)

// 공감 중복 확인용 브라우저 임의 ID
export function clientId() {
  let id = localStorage.getItem('myhome-client-id')
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem('myhome-client-id', id)
  }
  return id
}
