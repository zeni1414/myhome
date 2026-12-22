import { Link } from 'react-router-dom'
import { CATEGORIES, formatDate } from '../data/board.js'

export default function PostRows({ posts }) {
  if (posts.length === 0) return null
  return (
    <ul className="rows">
      {posts.map((post) => (
        <li key={post.id}>
          <Link to={`/board/${post.id}`}>
            <span className="plate static">{CATEGORIES[post.category]}</span>
            <span className="row-main">
              <span className="row-title">
                {post.title}
                {post.has_image && <span className="tag">사진</span>}
              </span>
              <span className="muted">
                {post.nickname} · {formatDate(post.created_at)}
                {post.place_name && ` · ${post.place_name}`}
              </span>
            </span>
            <span className="row-count muted">공감 {post.like_count} · 댓글 {post.comment_count}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
