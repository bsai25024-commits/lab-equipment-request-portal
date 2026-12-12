import { createRouter, createWebHistory } from "vue-router";
import { authState, fetchCurrentUser } from "../stores/auth";
import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import RequestsView from "../views/RequestsView.vue";
import ChangePasswordView from "../views/ChangePasswordView.vue";
import DiagnosticsView from "../views/DiagnosticsView.vue";

const routes = [
  {
    path: "/",
    redirect: "/requests",
  },
  {
    path: "/login",
    name: "login",
    component: LoginView,
    meta: { guestOnly: true },
  },
  {
    path: "/register",
    name: "register",
    component: RegisterView,
    meta: { guestOnly: true },
  },
  {
    path: "/requests",
    name: "requests",
    component: RequestsView,
    meta: { requiresAuth: true },
  },
  {
    path: "/change-password",
    name: "change-password",
    component: ChangePasswordView,
    meta: { requiresAuth: true },
  },
  {
    path: "/diagnostics",
    name: "diagnostics",
    component: DiagnosticsView,
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(async (to) => {
  if (!authState.loaded) {
    await fetchCurrentUser();
  }

  if (to.meta.requiresAuth && !authState.user) {
    return { name: "login" };
  }

  if (to.meta.guestOnly && authState.user) {
    return { name: "requests" };
  }

  return true;
});

export default router;
