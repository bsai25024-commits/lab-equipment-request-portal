<template>
  <div class="auth-wrapper">
    <section class="card auth-card">
      <h1>Change Password</h1>
      <p class="subtitle">
        Update credentials for <strong>{{ authState.user?.email }}</strong>
      </p>

      <div v-if="errorMsg" class="alert alert-error">{{ errorMsg }}</div>
      <div v-if="successMsg" class="alert alert-success">{{ successMsg }}</div>

      <form @submit.prevent="onSubmit" class="form-stack">
        <label class="field">
          <span>Current Password</span>
          <input
            v-model="oldPassword"
            type="password"
            placeholder="Enter current password"
            required
          />
        </label>

        <label class="field">
          <span>New Password (min 6 characters)</span>
          <input
            v-model="newPassword"
            type="password"
            minlength="6"
            placeholder="Enter new password"
            required
          />
        </label>

        <label class="field">
          <span>Confirm New Password</span>
          <input
            v-model="confirmPassword"
            type="password"
            minlength="6"
            placeholder="Re-enter new password"
            required
          />
        </label>

        <button type="submit" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? "Updating..." : "Update Password" }}
        </button>
      </form>
    </section>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { authState, changeUserPassword } from "../stores/auth";

const oldPassword = ref("");
const newPassword = ref("");
const confirmPassword = ref("");
const submitting = ref(false);
const errorMsg = ref("");
const successMsg = ref("");

async function onSubmit() {
  errorMsg.value = "";
  successMsg.value = "";

  if (newPassword.value !== confirmPassword.value) {
    errorMsg.value = "New password and confirmation do not match.";
    return;
  }

  submitting.value = true;
  try {
    const res = await changeUserPassword(oldPassword.value, newPassword.value);
    successMsg.value = res.message || "Password changed successfully.";
    oldPassword.value = "";
    newPassword.value = "";
    confirmPassword.value = "";
  } catch (err) {
    errorMsg.value = err.message;
  } finally {
    submitting.value = false;
  }
}
</script>
