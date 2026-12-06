<template>
  <AppShell>
    <div class="page-head">
      <h2>{{ $t("customers.title") }}</h2>
      <button class="btn" @click="showForm = true">{{ $t("customers.add") }}</button>
    </div>
    <div v-if="notice" class="flash ok">{{ notice }}</div>
    <div class="table-wrap" v-if="rows.length">
      <table>
        <thead>
          <tr><th>{{ $t("common.name") }}</th><th>{{ $t("common.phone") }}</th><th>{{ $t("common.email") }}</th><th>{{ $t("common.status") }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="c in rows" :key="c.id || c.client_id">
            <td>{{ c.name }}</td><td>{{ c.phone }}</td><td>{{ c.email }}</td>
            <td><span v-if="c._pending" class="badge pending">{{ $t("sync.outbox") }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">{{ $t("common.empty") }}</p>

    <div v-if="showForm" class="modal-backdrop" @click.self="showForm = false">
      <div class="modal">
        <h3>{{ $t("customers.add") }}</h3>
        <label>{{ $t("common.name") }}<input v-model="form.name" required /></label>
        <label>{{ $t("common.phone") }}<input v-model="form.phone" /></label>
        <label>{{ $t("common.email") }}<input v-model="form.email" type="email" /></label>
        <label>{{ $t("common.address") }}<input v-model="form.address" /></label>
        <div v-if="formError" class="error">{{ formError }}</div>
        <div class="modal-actions">
          <button class="btn" @click="save">{{ $t("common.save") }}</button>
          <button class="btn secondary" @click="showForm = false">{{ $t("common.cancel") }}</button>
        </div>
      </div>
    </div>
  </AppShell>
</template>

<script setup lang="ts">
const { t } = useI18n();
const off = useOffline();
const rows = ref<any[]>([]);
const showForm = ref(false);
const notice = ref("");
const formError = ref("");
const form = ref({ name: "", phone: "", email: "", address: "" });

async function reload() {
  rows.value = await off.list("customer", "/customers/");
}

async function save() {
  formError.value = "";
  try {
    const res = await off.create("customer", "/customers/", { ...form.value }, { ...form.value });
    notice.value = res.queued ? t("common.queued") : t("common.created");
    showForm.value = false;
    form.value = { name: "", phone: "", email: "", address: "" };
    await reload();
    setTimeout(() => (notice.value = ""), 4000);
  } catch (e: any) {
    formError.value = e?.message || "error";
  }
}

onMounted(reload);
</script>
