import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import PostRows from '../components/PostRows.jsx'
import { request } from '../data/api.js'
import { CATEGORIES } from '../data/board.js'
import { useLoad } from '../data/useLoad.js'

const SIZE = 20

export default function BoardPage() {
  const [params, setParams] = useSearchParams()
  const category = params.get('category') || ''
  const keyword = params.get('keyword') || ''
  const place = params.get('place') || ''
  const [input, setInput] = useState(keyword)
  const filter = new URLSearchParams({ category, keyword, place_id: place })
  if (!category) filter.delete('category')
  const filterKey = filter.toString()
  // "더 보기"를 누른 횟수는 검색 조건이 바뀌면 처음으로 돌아간다.
  const [more, setMore] = useState({ filterKey, pages: 1 })
  const pages = more.filterKey === filterKey ? more.pages : 1

  const list = useLoad(async (signal) => {
    const results = await Promise.all(
      Array.from({ length: pages }, (_, i) => request(`/api/posts?${filterKey}&page=${i + 1}&size=${SIZE}`, { signal })),
    )
    const seen = new Map(results.flatMap((r) => r.items).map((p) => [p.id, p]))
    return { items: [...seen.values()], total: results[0].total }
  }, `${filterKey}#${pages}`)

  // 더 불러오는 동안 이전 목록이 사라지지 않게 마지막 결과를 남겨 둔다.
  const [last, setLast] = useState({ filterKey: '', data: null })
  if (list.data && list.data !== last.data) setLast({ filterKey, data: list.data })
  const data = list.data || (last.filterKey === filterKey ? last.data : null)

  const update = (name, value) =>
    setParams((prev) => {
      const next = new URLSearchParams(prev)
      if (value) next.set(name, value)
      else next.delete(name)
      return next
    }, { replace: true })

  useEffect(() => {
    if (input.trim() === keyword) return undefined
    const timer = setTimeout(() => update('keyword', input.trim()), 400)
    return () => clearTimeout(timer)
  })

  return (
    <main className="narrow">
      <div className="section-head">
        <h1 className="page-title">익명 게시판</h1>
        <Link className="pill solid" to={place ? `/board/new?place=${place}` : '/board/new'}>글쓰기</Link>
      </div>

      <div className="tabs" role="tablist">
        {[['', '전체'], ...Object.entries(CATEGORIES)].map(([value, label]) => (
          <button key={value} role="tab" aria-selected={category === value} className={category === value ? 'active' : ''} onClick={() => update('category', value)}>
            {label}
          </button>
        ))}
      </div>

      <label className="sr-only" htmlFor="post-search">제목 검색</label>
      <input id="post-search" className="field" type="search" maxLength={50} placeholder="제목 검색" value={input} onChange={(e) => setInput(e.target.value)} />

      {place && (
        <p className="muted">
          선택한 여행지의 글만 보는 중입니다. <button className="link" onClick={() => update('place', '')}>전체 글 보기</button>
        </p>
      )}

      {list.error && (
        <div className="notice" role="alert">
          <div>
            <strong>글을 불러오지 못했습니다</strong>
            <span>{list.error.message}</span>
          </div>
          <button className="pill" onClick={list.reload}>다시 시도</button>
        </div>
      )}
      {!data && !list.error && <p role="status">불러오는 중…</p>}
      {data?.total === 0 && (
        <div className="notice dashed">
          <strong>{keyword ? '검색 결과가 없습니다' : '아직 글이 없어요'}</strong>
          <span>{keyword ? '다른 말로 검색해 보세요.' : '첫 글을 남겨 보세요.'}</span>
        </div>
      )}
      {data && <PostRows posts={data.items} />}
      {data && data.items.length < data.total && (
        <button className="pill more" disabled={list.loading} onClick={() => setMore({ filterKey, pages: pages + 1 })}>
          {list.loading ? '불러오는 중…' : '더 보기'}
        </button>
      )}
    </main>
  )
}
