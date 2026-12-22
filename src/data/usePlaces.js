import { useEffect, useState } from 'react'
import { fetchPlaces } from './tours.js'

const DEBOUNCE_MS = 400

// 검색어에 맞는 목록을 페이지 단위로 불러온다.
export function usePlaces(query) {
  const [request, setRequest] = useState({ keyword: '', page: 1 })
  const [result, setResult] = useState({ request: null, items: [], total: 0, error: '' })
  const [recommended, setRecommended] = useState([])

  // 글자를 칠 때마다 호출하지 않도록 잠시 기다린다. (개발계정은 하루 1,000건)
  useEffect(() => {
    const keyword = query.trim()
    const timer = setTimeout(
      () => setRequest((prev) => (prev.keyword === keyword ? prev : { keyword, page: 1 })),
      DEBOUNCE_MS,
    )
    return () => clearTimeout(timer)
  }, [query])

  useEffect(() => {
    const controller = new AbortController()
    const append = request.page > 1
    fetchPlaces(request, controller.signal)
      .then(({ items, total }) => {
        if (controller.signal.aborted) return
        setResult((prev) => {
          const seen = new Set(append ? prev.items.map((p) => p.id) : [])
          const merged = append ? [...prev.items, ...items.filter((p) => !seen.has(p.id))] : items
          return { request, items: merged, total, error: '' }
        })
        if (!request.keyword && !append) setRecommended(items.slice(0, 3))
      })
      .catch((error) => {
        if (controller.signal.aborted) return
        setResult((prev) => ({ request, items: append ? prev.items : [], total: append ? prev.total : 0, error: error.message }))
      })
    return () => controller.abort()
  }, [request])

  const loading = result.request !== request
  // 검색어가 바뀌는 중에는 이전 검색 결과를 보여 주지 않는다.
  const stale = result.request?.keyword !== request.keyword

  return {
    items: stale ? [] : result.items,
    total: stale ? 0 : result.total,
    error: loading ? '' : result.error,
    loading: loading || query.trim() !== request.keyword,
    hasMore: !stale && result.items.length < result.total,
    recommended,
    // 실패한 요청을 다시 보낼 때도 새 객체를 만들어 다시 실행되게 한다.
    loadMore: () => setRequest((prev) => ({ ...prev, page: prev.page + 1 })),
    retry: () => setRequest((prev) => ({ ...prev })),
  }
}
