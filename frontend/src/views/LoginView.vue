<template>
  <div class="auth-wrapper">
    <section class="card auth-card">
      <h1>Sign In</h1>
      <p class="subtitle">
        Log in to submit or review university lab equipment requests.
      </p>

      <div v-if="errorMsg" class="alert alert-error">{{ errorMsg }}</div>

      <form @submit.prevent="onSubmit" class="form-stack">
        <label class="field">
          <span>Email Address</span>
          <input
            v-model.trim="email"
            type="email"
            placeholder="bsai25024@itu.edu.pk"
            required
          />
        </label>

        <label class="field">
          <span>Password</span>
          <input
            v-model="password"
            type="password"
            placeholder="Enter your password"
            required
          />
        </label>

        <button type="submit" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? "Signing in..." : "Login" }}
        </button>
      </form>

      <p class="footer-note">
        Don't have an account?
        <router-link to="/register">Register here</router-link>
      </p>
    </section>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { loginUser } from "../stores/auth";

const router = useRouter();
const email = ref("");
const password = ref("");
const submitting = ref(false);
const errorMsg = ref("");

async function onSubmit() {
  errorMsg.value = "";
  submitting.value = true;
  try {
    await loginUser(email.value, password.value);
    router.push({ name: "requests" });
  } catch (err) {
    errorMsg.value = err.message;
  } finally {
    submitting.value = false;
  }
}
</script>
