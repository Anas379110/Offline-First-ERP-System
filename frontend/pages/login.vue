<template>
  <div class="login-page">
    <div class="login-card">
      <h1>{{ $t("app.name") }}</h1>
      <p class="sub">{{ $t("auth.title") }}</p>
      <div v-if="error" class="flash err">{{ $t("auth.error") }}</div>
      <form class="stack" @submit.prevent="submit">
        <div class="field">
          <label for="username">{{ $t("auth.username") }}</label>
          <input id="username" v-model="username" required autocomplete="username" />
        </div>
        <div class="field">
          <label for="password">{{ $t("auth.password") }}</label>
          <input id="password" v-model="password" type="password" required autocomplete="current-password" />
        </div>
        <button class="btn block" type="submit" :disabled="loading">
          {{ loading ? $t("common.loading") : $t("auth.submit") }}
        </button>
        <button class="btn ghost block" type="button" @click="toggleLocale">{{ otherLocaleLabel }}</button>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: false });

const { locale, locales, setLocale } = useI18n();
const auth = useAuthStore();
const config = useRuntimeConfig();

const username = ref("");
const password = ref("");
const loading = ref(false);
const error = ref(false);

const otherLocaleLabel = computed(() => {
  const other = locales.value.find((l) => l.code !== locale.value);
  return other ? other.name : "English";
});

function toggleLocale() {
  const other = locales.value.find((l) => l.code !== locale.value);
  if (other) setLocale(other.code);
}

async function submit() {
  loading.value = true;
  error.value = false;
  try {
    const resp = await fetch(`${config.public.apiBase}/auth/token/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.value, password: password.value }),
    });
    if (!resp.ok) throw new Error("bad credentials");
    const data = await resp.json();
    auth.setTokens(data.access, data.refresh);
    navigateTo("/");
  } catch {
    error.value = true;
  } finally {
    loading.value = false;
  }
}
</script>
