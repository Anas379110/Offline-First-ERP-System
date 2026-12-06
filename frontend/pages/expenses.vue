<template>
  <AppShell>
    <div class="page-head">
      <h2>{{ $t("expenses.title") }}</h2>
      <button class="btn" @click="showForm = true">{{ $t("expenses.add") }}</button>
    </div>
    <div v-if="notice" class="flash ok">{{ notice }}</div>
    <div class="table-wrap" v-if="rows.length">
      <table>
        <thead>
          <tr><th>{{ $t("expenses.expense_title") }}</th><th>{{ $t("expenses.category") }}</th><th>{{ $t("expenses.amount") }}</th><th>{{ $t("common.date") }}</th><th>{{ $t("common.status") }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="e in rows" :key="e.id || e.client_id">
            <td>{{ e.title }}</td><td>{{ e.category }}</td><td>{{ e.amount }}</td><td>{{ e.expense_date }}</td>
            <td><span v-if="e._pending" class="badge pending">{{ $t("sync.outbox") }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">{{ $t("common.empty") }}</p>

    <div v-if="showForm" class="modal-backdrop" @click.self="showForm = false">
      <div class="modal">
        <h3>{{ $t("expenses.add") }}</h3>
        <label>{{ $t("expenses.expense_title") }}<input v-model="form.title" required /></label>
        <label>{{ $t("expenses.category") }}<input v-model="form.category" /></label>
        <label>{{ $t("expenses.amount") }}<input v-model="form.amount" type="number" step="0.01" min="0" required /></label>
        <label>{{ $t("common.date") }}<input v-model="form.expense_date" type="date" required /></label>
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
const form = ref({ title: "", category: "", amount: "", expense_date: new Date().toISOString().slice(0, 10) });

async function reload() {
  rows.value = await off.list("expense", "/expenses/");
}

async function save() {
  formError.value = "";
  try {
    const res = await off.create("expense", "/expenses/", { ...form.value }, { ...form.value });
    notice.value = res.queued ? t("common.queued") : t("common.created");
    showForm.value = false;
    form.value = { title: "", category: "", amount: "", expense_date: new Date().toISOString().slice(0, 10) };
    await reload();
    setTimeout(() => (notice.value = ""), 4000);
  } catch (e: any) {
    formError.value = e?.message || "error";
  }
}

onMounted(reload);
</script>
