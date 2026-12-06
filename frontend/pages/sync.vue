<template>
  <AppShell>
    <div class="page-head">
      <h2>{{ $t("sync.title") }}</h2>
      <button class="btn" :disabled="off.syncing.value || !off.online.value" @click="doSync">
        {{ off.syncing.value ? $t("sync.syncing") : $t("sync.now") }}
      </button>
    </div>
    <p>{{ $t("sync.explain") }}</p>
    <div class="stat-grid">
      <div class="stat"><div class="num">{{ off.online.value ? $t("sync.online") : $t("sync.offline") }}</div><div class="lbl">{{ $t("common.status") }}</div></div>
      <div class="stat"><div class="num">{{ off.pendingCount.value }}</div><div class="lbl">{{ $t("sync.pending") }}</div></div>
      <div class="stat"><div class="num">{{ off.lastSyncAt.value ? off.lastSyncAt.value.slice(0, 19).replace('T', ' ') : $t("sync.never") }}</div><div class="lbl">{{ $t("sync.last") }}</div></div>
    </div>
    <div v-if="serverCounts" class="panel">
      <p>{{ $t("sync.server_counts", serverCounts) }}</p>
    </div>
    <div v-if="off.lastSyncResult.value" class="flash ok">{{ off.lastSyncResult.value }}</div>

    <h3>{{ $t("sync.outbox") }}</h3>
    <div class="table-wrap" v-if="ops.length">
      <table>
        <thead><tr><th>op_id</th><th>{{ $t("sync.op_entity") }}</th><th>{{ $t("sync.op_action") }}</th><th>{{ $t("sync.op_result") }}</th></tr></thead>
        <tbody>
          <tr v-for="op in ops" :key="op.op_id" class="sync-op">
            <td>{{ op.op_id.slice(0, 8) }}…</td>
            <td>{{ op.entity }}</td>
            <td>{{ op.action }}</td>
            <td>{{ op.last_error ? op.last_error : $t("sync.pending") }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">{{ $t("common.empty") }}</p>
  </AppShell>
</template>

<script setup lang="ts">
const { request } = useApi();
const off = useOffline();
const ops = ref<any[]>([]);
const serverCounts = ref<any>(null);

async function reload() {
  ops.value = await off.outboxOps();
  if (off.online.value) {
    try { serverCounts.value = await request("/sync/status/"); } catch { serverCounts.value = null; }
  }
}

async function doSync() {
  await off.syncNow();
  await reload();
}

onMounted(reload);
</script>
