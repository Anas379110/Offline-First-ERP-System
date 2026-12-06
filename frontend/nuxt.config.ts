export default defineNuxtConfig({
  compatibilityDate: "2026-01-01",
  devtools: { enabled: false },

  modules: ["@pinia/nuxt", "@nuxtjs/i18n"],

  i18n: {
    locales: [
      { code: "ar", iso: "ar-SY", name: "العربية", dir: "rtl", file: "ar.json" },
      { code: "en", iso: "en-US", name: "English", dir: "ltr", file: "en.json" },
    ],
    langDir: "locales/",
    defaultLocale: "ar",
    strategy: "no_prefix",
    detectBrowserLanguage: {
      useCookie: true,
      cookieKey: "offlineerp_i18n",
      redirectOn: "root",
    },
  },

  css: ["~/assets/css/main.css"],

  app: {
    head: {
      title: "Offline-First ERP — ERP يعمل بدون إنترنت",
      link: [{ rel: "manifest", href: "/manifest.webmanifest" }],
      meta: [
        { property: "og:type", content: "website" },
        { property: "og:title", content: "Offline-First ERP — ERP يعمل بدون إنترنت" },
        { property: "og:description", content: "ERP يعمل بدون إنترنت: منتجات وعملاء وفواتير ومصاريف مع مزامنة تلقائية عند عودة الاتصال — بالعربية والإنجليزية." },
        { property: "og:image", content: "https://offline-first-erp-system.vercel.app/og.png" },
        { property: "og:image:width", content: "1200" },
        { property: "og:image:height", content: "630" },
        { name: "twitter:card", content: "summary_large_image" },
        { name: "twitter:image", content: "https://offline-first-erp-system.vercel.app/og.png" },
        { name: "theme-color", content: "#16324F" },
        { name: "description", content: "ERP يعمل بدون إنترنت: منتجات وعملاء وفواتير ومصاريف مع مزامنة تلقائية عند عودة الاتصال — بالعربية والإنجليزية." },
        { name: "mobile-web-app-capable", content: "yes" },
      ],
    },
  },

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1",
    },
  },
})
