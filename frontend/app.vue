<template>
  <NuxtPage />
</template>

<script setup lang="ts">
const { locale, locales } = useI18n();

const dir = computed(() => (locale.value === "ar" ? "rtl" : "ltr"));

useHead(() => ({
  htmlAttrs: { lang: locale.value, dir: dir.value },
}));
</script>
