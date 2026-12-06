<template>
  <AppShell>
    <div class="page-head">
      <h2>{{ $t("invoices.title") }}</h2>
      <button class="btn" @click="openForm">{{ $t("invoices.add") }}</button>
    </div>
    <div v-if="notice" class="flash ok">{{ notice }}</div>
    <div v-if="actionError" class="flash err">{{ actionError }}</div>
    <div class="table-wrap" v-if="rows.length">
      <table>
        <thead>
          <tr>
            <th>{{ $t("invoices.number") }}</th><th>{{ $t("invoices.customer") }}</th>
            <th>{{ $t("invoices.issue_date") }}</th><th>{{ $t("common.total") }}</th>
            <th>{{ $t("common.status") }}</th><th>{{ $t("common.actions") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="inv in rows" :key="inv.id || inv.client_id">
            <td>{{ inv.number || "—" }}</td>
            <td>{{ inv.customer_name || customerName(inv.customer) }}</td>
            <td>{{ inv.issue_date }}</td>
            <td>{{ inv.total }}</td>
            <td>
              <span class="badge" :class="inv.status">{{ $t("invoices." + (inv.status || "draft")) }}</span>
              <span v-if="inv._pending" class="badge pending">{{ $t("sync.outbox") }}</span>
            </td>
            <td class="row-actions">
              <button v-if="inv.id && inv.status === 'draft'" class="btn small" @click="post(inv)">{{ $t("invoices.post") }}</button>
              <button v-if="inv.id && inv.status === 'posted'" class="btn small danger" @click="cancelInv(inv)">{{ $t("invoices.cancel_invoice") }}</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">{{ $t("common.empty") }}</p>

    <div v-if="showForm" class="modal-backdrop" @click.self="showForm = false">
      <div class="modal">
        <h3>{{ $t("invoices.add") }}</h3>
        <label>{{ $t("invoices.customer") }}
          <select v-model="form.customer">
            <option v-for="c in customers" :key="c.id || c.client_id" :value="c.id || c.client_id">{{ c.name }}</option>
          </select>
        </label>
        <label>{{ $t("invoices.issue_date") }}<input v-model="form.issue_date" type="date" required /></label>
        <label>{{ $t("invoices.notes") }}<input v-model="form.notes" /></label>
        <div class="lines-editor">
          <strong>{{ $t("invoices.lines") }}</strong>
          <div v-for="(line, i) in form.lines" :key="i" class="item-row">
            <select v-model="line.product">
              <option v-for="p in products" :key="p.id || p.client_id" :value="p.id || p.client_id">
                {{ p.sku }} — {{ locale === 'ar' && p.name_ar ? p.name_ar : p.name }}
              </option>
            </select>
            <input v-model.number="line.qty" type="number" min="1" :placeholder="$t('invoices.qty')" />
            <input v-model="line.unit_price" type="number" step="0.01" min="0" :placeholder="$t('invoices.unit_price')" />
          </div>
          <button class="btn small secondary" type="button" @click="addLine">{{ $t("invoices.add_line") }}</button>
          <p><strong>{{ $t("common.total") }}: {{ formTotal }}</strong></p>
        </div>
        <label class="toggle"><input v-model="form.post" type="checkbox" /> {{ $t("invoices.post_now") }}</label>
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
const { t, locale } = useI18n();
const { request } = useApi();
const off = useOffline();
const rows = ref<any[]>([]);
const customers = ref<any[]>([]);
const products = ref<any[]>([]);
const showForm = ref(false);
const notice = ref("");
const formError = ref("");
const actionError = ref("");
const form = ref<any>({ customer: null, issue_date: new Date().toISOString().slice(0, 10), notes: "", lines: [], post: false });

const formTotal = computed(() =>
  form.value.lines.reduce((sum: number, l: any) => sum + (Number(l.qty) || 0) * (Number(l.unit_price) || 0), 0).toFixed(2)
);

function customerName(ref: any) {
  const c = customers.value.find((x) => x.id === ref || x.client_id === ref);
  return c ? c.name : "";
}

function addLine() {
  const p = products.value[0];
  form.value.lines.push({ product: p ? (p.id || p.client_id) : null, qty: 1, unit_price: p ? p.price : "0.00" });
}

async function reload() {
  rows.value = await off.list("invoice", "/invoices/");
  customers.value = await off.list("customer", "/customers/");
  products.value = await off.list("product", "/products/");
}

function openForm() {
  form.value = { customer: customers.value[0] ? (customers.value[0].id || customers.value[0].client_id) : null, issue_date: new Date().toISOString().slice(0, 10), notes: "", lines: [], post: false };
  addLine();
  showForm.value = true;
}

async function save() {
  formError.value = "";
  try {
    const res = await off.create("invoice", "/invoices/", { ...form.value }, {
      ...form.value,
      total: formTotal.value,
      status: "draft",
      customer_name: customerName(form.value.customer),
    });
    notice.value = res.queued ? t("common.queued") : t("common.created");
    showForm.value = false;
    await reload();
    setTimeout(() => (notice.value = ""), 4000);
  } catch (e: any) {
    formError.value = e?.message || "error";
  }
}

async function post(inv: any) {
  actionError.value = "";
  try {
    await request(`/invoices/${inv.id}/post_invoice/`, { method: "POST" });
    await reload();
  } catch (e: any) {
    actionError.value = e?.message || "error";
  }
}

async function cancelInv(inv: any) {
  actionError.value = "";
  try {
    await request(`/invoices/${inv.id}/cancel/`, { method: "POST" });
    await reload();
  } catch (e: any) {
    actionError.value = e?.message || "error";
  }
}

onMounted(reload);
</script>
