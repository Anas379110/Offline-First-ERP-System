export default defineNuxtRouteMiddleware((to) => {
  if (!import.meta.client) return;
  const auth = useAuthStore();
  auth.load();
  if (to.path === "/login") {
    if (auth.isAuthenticated) return navigateTo("/");
    return;
  }
  if (!auth.isAuthenticated) return navigateTo("/login");
});
