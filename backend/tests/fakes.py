"""테스트용 DB·저장소. Supabase 대신 메모리에 담는다."""

from app.db import DbError, now_iso

DEFAULTS = {
    "posts": {"like_count": 0, "comment_count": 0, "report_count": 0, "status": "visible", "ip_hash": ""},
    "comments": {"report_count": 0, "status": "visible", "ip_hash": ""},
    "reports": {"detail": "", "resolved": False},
}
UNIQUE = {"reports": ("target_type", "target_id", "reporter_hash"), "post_likes": ("post_id", "voter_hash")}


def matches(row, where):
    checks = {
        "eq": lambda a, b: a == b,
        "neq": lambda a, b: a != b,
        "gte": lambda a, b: a >= b,
        "lt": lambda a, b: a < b,
        "in": lambda a, b: a in b,
        "contains": lambda a, b: b.lower() in a.lower(),
    }
    return all(checks[op](row.get(column), value) for column, op, value in where)


class MemoryDb:
    def __init__(self):
        self.tables: dict[str, list[dict]] = {}
        self.next_id = 0

    def rows(self, table, where=()):
        return [r for r in self.tables.setdefault(table, []) if matches(r, where)]

    async def select(self, table, where=(), *, order="", offset=0, limit=None):
        rows = self.rows(table, where)
        if order:
            column, direction = order.split(".")
            rows = sorted(rows, key=lambda r: r[column], reverse=direction == "desc")
        rows = rows[offset:]
        return [dict(r) for r in rows[:limit]]

    async def count(self, table, where=()):
        return len(self.rows(table, where))

    async def insert(self, table, row):
        unique = UNIQUE.get(table)
        if unique and self.rows(table, [(c, "eq", row[c]) for c in unique]):
            raise DbError("이미 처리된 요청입니다.", 409)
        self.next_id += 1
        saved = DEFAULTS.get(table, {}) | {"id": self.next_id, "created_at": now_iso()} | row
        self.tables.setdefault(table, []).append(saved)
        return dict(saved)

    async def update(self, table, where, values):
        rows = self.rows(table, where)
        for row in rows:
            row.update(values)
        return [dict(r) for r in rows]

    async def delete(self, table, where):
        rows = self.rows(table, where)
        self.tables[table] = [r for r in self.tables[table] if r not in rows]
        return rows


class MemoryStorage:
    def __init__(self):
        self.files: dict[str, bytes] = {}
        self._count = 0

    async def save(self, data):
        self._count += 1
        name = f"{self._count}.webp"
        self.files[name] = data
        return name

    async def delete(self, paths):
        for path in paths:
            self.files.pop(path, None)

    def url(self, path):
        return f"/images/{path}"
