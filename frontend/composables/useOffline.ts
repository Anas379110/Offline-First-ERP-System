import Dexie, { type Table } from "dexie";

export interface OutboxOp {
  id?: number;
  op_id: string;
  entity: "product" | "customer" | "expense" | "invoice";
  action: "create" | "post";
  payload: Record<string, any>;
  created_at: string;
  last_error?: string;
}

interface CacheRow {
  key: string;
  entity: string;
  data: any;
  pending?: boolean;
}

class OfflineErpDb extends Dexie {
  outbox!: Table<OutboxOp, number>;
  cache!: Table<CacheRow, string>;
  meta!: Table<{ key: string; value: string }, string>;

  constructor() {
    super("offline-erp");
    this.version(1).stores({
      outbox: "++id, op_id, entity",
      cache: "key, entity",
      meta: "key",
    });
  }
}

let db: OfflineErpDb | null = null;
function getDb(): OfflineErpDb {
  if (!db) db = new OfflineErpDb();
  return db;
}

const online = ref(true);
const pendingCount = ref(0);
const syncing = ref(false);
const lastSyncAt = ref<string>("");
const lastSyncResult = ref<string>("");

function cacheKey(entity: string, row: any): string {
  return `${entity}:${row.id ?? row.client_id}`;
}

async function refreshPending() {
  if (!import.meta.client) return;
  pendingCount.value = await getDb().outbox.count();
}

export function useOffline() {
  const api = useApi();

  async function cacheList(entity: string, rows: any[]) {
    const table = getDb().cache;
    const existing = await table.where("entity").equals(entity).toArray();
    const freshKeys = new Set(rows.map((r) => cacheKey(entity, r)));
    // keep optimistic (pending) rows that the server does not know yet
    await table.bulkPut(rows.map((r) => ({ key: cacheKey(entity, r), entity, data: r, pending: false })));
  }

  async function cachedList(entity: string): Promise<any[]> {
    const rows = await getDb().cache.where("entity").equals(entity).toArray();
    return rows.map((r) => ({ ...r.data, _pending: r.pending || undefined }));
  }

  async function list(entity: string, path: string): Promise<any[]> {
    try {
      const rows = await api.request<any[]>(path);
      await cacheList(entity, rows);
      return cachedList(entity);
    } catch {
      return cachedList(entity);
    }
  }

  async function enqueue(entity: OutboxOp["entity"], action: OutboxOp["action"], payload: Record<string, any>) {
    if (!payload.client_id) payload.client_id = crypto.randomUUID();
    const op: OutboxOp = {
      op_id: crypto.randomUUID(),
      entity,
      action,
      payload,
      created_at: new Date().toISOString(),
    };
    await getDb().outbox.add(op);
    await refreshPending();
    return op;
  }

  /** Create locally first; push immediately when online, else queue. */
  async function create(entity: OutboxOp["entity"], path: string, payload: Record<string, any>, optimistic: Record<string, any>) {
    const client_id = crypto.randomUUID();
    const full = { ...payload, client_id };
    if (online.value) {
      try {
        const saved = await api.request<any>(path, { method: "POST", body: JSON.stringify(full) });
        await getDb().cache.put({ key: cacheKey(entity, saved), entity, data: saved, pending: false });
        return { saved, queued: false };
      } catch (err: any) {
        if (err?.status) throw err; // a real API error (validation), not a network drop
      }
    }
    await enqueue(entity, "create", full);
    await getDb().cache.put({
      key: cacheKey(entity, { client_id }), entity,
      data: { ...optimistic, client_id }, pending: true,
    });
    return { queued: true, client_id };
  }

  async function outboxOps(): Promise<OutboxOp[]> {
    return getDb().outbox.orderBy("id").toArray();
  }

  async function syncNow(): Promise<{ applied: number; duplicates: number; errors: number }> {
    if (syncing.value) return { applied: 0, duplicates: 0, errors: 0 };
    syncing.value = true;
    lastSyncResult.value = "";
    try {
      const ops = await outboxOps();
      let applied = 0, duplicates = 0, errors = 0;
      if (ops.length) {
        const resp = await api.request<any>("/sync/push/", {
          method: "POST",
          body: JSON.stringify({ ops: ops.map(({ op_id, entity, action, payload }) => ({ op_id, entity, action, payload })) }),
        });
        const results: any[] = resp.results || [];
        for (const op of ops) {
          const r = results.find((x) => x.op_id === op.op_id);
          if (!r) continue;
          if (r.result === "applied") {
            applied++;
            await getDb().outbox.delete(op.id!);
            // drop the optimistic row; the pull below replaces it with server truth
            await getDb().cache.delete(`${op.entity}:${op.payload.client_id}`);
          } else if (r.result === "duplicate") {
            duplicates++;
            await getDb().outbox.delete(op.id!);
          } else {
            errors++;
            await getDb().outbox.update(op.id!, { last_error: r.detail || "error" });
          }
        }
      }
      // pull server changes since the last watermark
      const since = (await getDb().meta.get("pull_since"))?.value || "";
      const pulled = await api.request<any>(`/sync/pull/${since ? `?since=${encodeURIComponent(since)}` : ""}`);
      for (const entity of ["products", "customers", "invoices", "expenses"] as const) {
        const singular = entity.slice(0, -1);
        if (Array.isArray(pulled[entity])) await cacheList(singular, pulled[entity]);
      }
      if (pulled.server_time) {
        await getDb().meta.put({ key: "pull_since", value: pulled.server_time });
        lastSyncAt.value = pulled.server_time;
      }
      lastSyncResult.value = `${applied} applied, ${duplicates} duplicates, ${errors} errors`;
      await refreshPending();
      return { applied, duplicates, errors };
    } finally {
      syncing.value = false;
    }
  }

  async function loadMeta() {
    const v = (await getDb().meta.get("pull_since"))?.value;
    if (v) lastSyncAt.value = v;
  }

  onMounted(() => {
    online.value = navigator.onLine;
    loadMeta();
    refreshPending();
    window.addEventListener("online", () => { online.value = true; });
    window.addEventListener("offline", () => { online.value = false; });
  });

  return {
    online, pendingCount, syncing, lastSyncAt, lastSyncResult,
    list, create, enqueue, outboxOps, syncNow, refreshPending, cachedList,
  };
}
