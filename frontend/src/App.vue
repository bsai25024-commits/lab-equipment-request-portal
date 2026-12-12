<template>
  <div class="app-shell">
    <header class="portal-navbar topbar">
      <div class="topbar-inner">
        <div class="brand">
          <span class="brand-badge">ITU CN Lab</span>
          <router-link to="/requests" class="brand-title">
            Lab Equipment Request Portal
          </router-link>
        </div>

        <nav class="nav-links">
          <template v-if="authState.user">
            <router-link to="/requests" class="nav-link">Equipment Requests</router-link>
            <router-link to="/change-password" class="nav-link">Change Password</router-link>
            <router-link to="/diagnostics" class="nav-link">Network Status</router-link>
          </template>
          <template v-else>
            <router-link to="/login" class="nav-link">Login</router-link>
            <router-link to="/register" class="nav-link">Register</router-link>
            <router-link to="/diagnostics" class="nav-link">Network Status</router-link>
          </template>
        </nav>

        <div v-if="authState.user" class="user-bar">
          <div class="user-meta">
            <span class="user-name">{{ authState.user.full_name }}</span>
            <span class="role-pill" :class="authState.user.role">
              {{ authState.user.role.toUpperCase() }}
            </span>
          </div>
          <button type="button" class="btn btn-outline btn-sm" @click="handleLogout">
            Logout
          </button>
        </div>
      </div>
    </header>

    <main class="main-container">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router";
import { authState, logoutUser } from "./stores/auth";

const router = useRouter();

async function handleLogout() {
  await logoutUser();
  router.push({ name: "login" });
}
</script>


