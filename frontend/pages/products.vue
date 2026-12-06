<template>
  <AppShell>
    <div class="page-head">
      <h2>{{ $t("products.title") }}</h2>
      <button class="btn" @click="showForm = true">{{ $t("products.add") }}</button>
    </div>
    <div v-if="notice" class="flash ok">{{ notice }}</div>
    <div class="table-wrap" v-if="rows.length">
      <table>
        <thead>
          <tr>
            <th>{{ $t("products.sku") }}</th><th>{{ $t("common.name") }}</th>
            <th>{{ $t("products.price") }}</th><th>{{ $t("products.stock") }}</th><th>{{ $t("common.status") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in rows" :key="p.id || p.client_id">
            <td>{{ p.sku }}</td>
            <td>{{ locale === 'ar' && p.name_ar ? p.name_ar : p.name }}</td>
            <td>{{ p.price }}</td>
            <td>{{ p.stock_qty }}</td>
            <td><span v-if="p._pending" class="badge pending">{{ $t("sync.outbox") }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">{{ $t("common.empty") }}</p>

    <div v-if="showForm" class="modal-backdrop" @click.self="showForm = false">
      <div class="modal">
        <h3>{{ $t("products.add") }}</h3>
        <label>{{ $t("products.sku") }}<input v-model="form.sku" required /></label>
        <label>{{ $t("products.name") }}<input v-model="form.name" required /></label>
        <label>{{ $t("products.name_ar") }}<input v-model="form.name_ar" /></label>
        <label>{{ $t("products.price") }}<input v-model="form.price" type="number" step="0.01" min="0" required /></label>
        <label>{{ $t("products.stock") }}<input v-model.number="form.stock_qty" type="number" min="0" required /></label>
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
const { locale } = useI18n();
const { t } = useI18n();
const off = useOffline();
const rows = ref<any[]>([]);
const showForm = ref(false);
const notice = ref("");
const formError = ref("");
const form = ref({ sku: "", name: "", name_ar: "", price: "", stock_qty: 0 });

async function reload() {
  rows.value = await off.list("product", "/products/");
}

async function save() {
  formError.value = "";
  try {
    const res = await off.create("product", "/products/", { ...form.value }, { ...form.value });
    notice.value = res.queued ? t("common.queued") : t("common.created");
    showForm.value = false;
    form.value = { sku: "", name: "", name_ar: "", price: "", stock_qty: 0 };
    await reload();
    setTimeout(() => (notice.value = ""), 4000);
  } catch (e: any) {
    formError.value = e?.message || "error";
  }
}

onMounted(reload);
</script>
