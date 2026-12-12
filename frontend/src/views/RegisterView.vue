<template>
  <div class="auth-wrapper">
    <section class="card auth-card">
      <h1>Create Account</h1>
      <p class="subtitle">
        Register as a student to request hardware and lab equipment.
      </p>

      <div v-if="errorMsg" class="alert alert-error">{{ errorMsg }}</div>
      <div v-if="successMsg" class="alert alert-success">{{ successMsg }}</div>

      <form @submit.prevent="onSubmit" class="form-stack">
        <label class="field">
          <span>Full Name</span>
          <input
            v-model.trim="fullName"
            type="text"
            minlength="2"
            maxlength="100"
            placeholder="Mahad Yaser"
            required
          />
        </label>

        <label class="field">
          <span>University Email</span>
          <input
            v-model.trim="email"
            type="email"
            placeholder="bsai25024@itu.edu.pk"
            required
          />
        </label>

        <label class="field">
          <span>Password (min 6 characters)</span>
          <input
            v-model="password"
            type="password"
            minlength="6"
            placeholder="Choose a strong password"
            required
          />
        </label>

        <button type="submit" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? "Creating account..." : "Register" }}
        </button>
      </form>

      <p class="footer-note">
        Already have an account?
        <router-link to="/login">Sign in</router-link>
      </p>
    </section>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { registerUser } from "../stores/auth";

const router = useRouter();
const fullName = ref("");
const email = ref("");
const password = ref("");
const submitting = ref(false);
const errorMsg = ref("");
const successMsg = ref("");

async function onSubmit() {
  errorMsg.value = "";
  successMsg.value = "";
  submitting.value = true;
  try {
    await registerUser(fullName.value, email.value, password.value);
    successMsg.value = "Account created! Redirecting to login...";
    setTimeout(() => {
      router.push({ name: "login" });
    }, 900);
  } catch (err) {
    errorMsg.value = err.message;
  } finally {
    submitting.value = false;
  }
}
</script>
