<template>
  <AppShell>
    <div class="page-head"><h2>{{ $t("dashboard.title") }}</h2></div>
    <div v-if="d" class="stat-grid">
      <div class="stat"><div class="num">{{ d.products }}</div><div class="lbl">{{ $t("dashboard.products") }}</div></div>
      <div class="stat"><div class="num">{{ d.customers }}</div><div class="lbl">{{ $t("dashboard.customers") }}</div></div>
      <div class="stat"><div class="num">{{ d.invoices_posted }}</div><div class="lbl">{{ $t("dashboard.posted") }}</div></div>
      <div class="stat"><div class="num">{{ d.invoices_draft }}</div><div class="lbl">{{ $t("dashboard.draft") }}</div></div>
      <div class="stat"><div class="num">{{ d.sales_total }}</div><div class="lbl">{{ $t("dashboard.sales_total") }}</div></div>
      <div class="stat"><div class="num">{{ d.sales_this_month }}</div><div class="lbl">{{ $t("dashboard.sales_month") }}</div></div>
      <div class="stat"><div class="num">{{ d.expenses_total }}</div><div class="lbl">{{ $t("dashboard.expenses") }}</div></div>
      <div class="stat"><div class="num">{{ d.low_stock }}</div><div class="lbl">{{ $t("dashboard.low_stock") }}</div></div>
      <div class="stat"><div class="num">{{ d.synced_operations }}</div><div class="lbl">{{ $t("dashboard.synced") }}</div></div>
    </div>
    <p v-else class="empty">{{ $t("common.loading") }}</p>
  </AppShell>
</template>

<script setup lang="ts">
const { request } = useApi();
const d = ref<any>(null);
onMounted(async () => { d.value = await request("/dashboard/"); });
</script>
