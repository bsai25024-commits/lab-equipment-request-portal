import { reactive } from "vue";
import { apiRequest } from "../api/client";

export const authState = reactive({
  user: null,
  loaded: false,
  loading: false,
});

export async function fetchCurrentUser() {
  authState.loading = true;
  try {
    const res = await apiRequest("/api/v1/auth/me");
    authState.user = res.data;
  } catch {
    authState.user = null;
  } finally {
    authState.loaded = true;
    authState.loading = false;
  }
  return authState.user;
}

export async function loginUser(email, password) {
  await apiRequest("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  // Read user identity & role from /api/v1/auth/me (HttpOnly cookie cannot be read by JS)
  return await fetchCurrentUser();
}

export async function registerUser(full_name, email, password) {
  return await apiRequest("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({ full_name, email, password }),
  });
}

export async function changeUserPassword(old_password, new_password) {
  return await apiRequest("/api/v1/auth/change-password", {
    method: "POST",
    body: JSON.stringify({ old_password, new_password }),
  });
}

export async function logoutUser() {
  try {
    await apiRequest("/api/v1/auth/logout", { method: "POST" });
  } finally {
    authState.user = null;
    authState.loaded = true;
  }
}
