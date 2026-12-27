/**
 * D-03 RC2 FINAL-A/B 격리 하네스 — @workspace/db 대체 mock.
 *  · 운영 DB·네트워크 접속 없음. 초기 `db.select().from(dartDisclosures).where(...).limit(1)` 만
 *    fixture 행 1개를 돌려주고, 그 밖의 조회는 빈 배열을 돌려준다.
 *  · 쓰기(update/insert/delete)는 호출되면 즉시 예외 — dryRun 관측이 쓰기 경로로 새지 않음을 강제한다.
 */
// 테이블 정의(drizzle 스키마)는 실제 모듈을 그대로 re-export — 값 비교·컬럼 참조만 쓰고 DB 에는 접속하지 않는다.
export * from "../tree/lib/db/src/schema/index.ts";

type MockState = { row: Record<string, unknown> | null; queries: Array<Record<string, unknown>> };
const state: MockState = { row: null, queries: [] };
export const __mockDbState = state;
export function __setDbRow(row: Record<string, unknown> | null): void {
  state.row = row;
  state.queries = [];
}

function makeSelect(): unknown {
  let limit: number | null = null;
  let hasOrder = false;
  let table: unknown = null;
  const node: Record<string, unknown> = {
    from(t: unknown) { table = t; return node; },
    where() { return node; },
    orderBy() { hasOrder = true; return node; },
    limit(n: number) { limit = n; return node; },
    offset() { return node; },
    then(resolve: (v: unknown) => unknown, reject: (e: unknown) => unknown) {
      return Promise.resolve(resolveRows()).then(resolve, reject);
    },
  };
  const resolveRows = (): unknown[] => {
    const name = (table as Record<symbol, unknown> | null)?.[Symbol.for("drizzle:Name")] ?? null;
    state.queries.push({ table: name, limit, hasOrder });
    if (limit === 1 && !hasOrder && state.row) return [state.row];
    return [];
  };
  return node;
}

const forbidden = (op: string) => () => {
  throw new Error(`mock-db: write operation forbidden in isolated observation (${op})`);
};

export const db: unknown = new Proxy({}, {
  get(_target, prop) {
    if (prop === "select") return () => makeSelect();
    if (prop === "update" || prop === "insert" || prop === "delete") return forbidden(String(prop));
    if (prop === "execute") return async () => ({ rows: [] });
    if (prop === "transaction") return async (fn: (tx: unknown) => unknown) => fn(db);
    if (prop === "query") return {};
    return undefined;
  },
});

export const pool: unknown = {
  query: async () => ({ rows: [] }),
  connect: async () => { throw new Error("mock-db: pool.connect forbidden"); },
  end: async () => undefined,
  on: () => undefined,
};
