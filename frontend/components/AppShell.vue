<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand-block">
        <h1>{{ $t("app.name") }}</h1>
        <p>{{ $t("app.tagline") }}</p>
      </div>
      <nav>
        <NuxtLink to="/" :class="{ active: route.path === '/' }">{{ $t("nav.dashboard") }}</NuxtLink>
        <NuxtLink to="/products" :class="{ active: route.path === '/products' }">{{ $t("nav.products") }}</NuxtLink>
        <NuxtLink to="/customers" :class="{ active: route.path === '/customers' }">{{ $t("nav.customers") }}</NuxtLink>
        <NuxtLink to="/invoices" :class="{ active: route.path === '/invoices' }">{{ $t("nav.invoices") }}</NuxtLink>
        <NuxtLink to="/expenses" :class="{ active: route.path === '/expenses' }">{{ $t("nav.expenses") }}</NuxtLink>
        <NuxtLink to="/sync" :class="{ active: route.path === '/sync' }">
          {{ $t("nav.sync") }}
          <span v-if="off.pendingCount.value > 0" class="badge">{{ off.pendingCount.value }}</span>
        </NuxtLink>
      </nav>
      <div class="sidebar-foot">
        <span class="conn" :class="off.online.value ? 'on' : 'off'">
          {{ off.online.value ? $t("sync.online") : $t("sync.offline") }}
        </span>
        <button class="lang-switch" @click="toggleLocale">{{ otherLocaleLabel }}</button>
        <button class="lang-switch" @click="logout">{{ $t("nav.logout") }}</button>
      </div>
    </aside>
    <main class="main">
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
const route = useRoute();
const { locale, locales, setLocale } = useI18n();
const auth = useAuthStore();
const off = useOffline();

const otherLocaleLabel = computed(() => {
  const other = locales.value.find((l) => l.code !== locale.value);
  return other ? other.name : "English";
});

function toggleLocale() {
  const other = locales.value.find((l) => l.code !== locale.value);
  if (other) setLocale(other.code);
}

function logout() {
  auth.clear();
  navigateTo("/login");
}
</script>
