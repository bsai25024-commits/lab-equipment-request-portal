<template>
  <div class="diag-grid">
    <section class="card">
      <div class="list-header">
        <div>
          <h2>Backend Health (`/api/v1/health`)</h2>
          <p class="subtitle">Verifies Nginx → VM2 FastAPI → PostgreSQL connectivity.</p>
        </div>
        <button type="button" class="btn btn-outline btn-sm" @click="refreshAll" :disabled="loading">
          {{ loading ? "Checking..." : "Run Check" }}
        </button>
      </div>

      <div v-if="errorMsg" class="alert alert-error">{{ errorMsg }}</div>

      <pre v-if="healthData" class="json-box">{{ JSON.stringify(healthData, null, 2) }}</pre>
    </section>

    <section class="card">
      <h2>Proxy & Client Identity (`/api/v1/whoami`)</h2>
      <p class="subtitle">
        Shows VM1 Nginx proxy IP (`client_ip`) vs forwarded laptop IP (`x_real_ip`).
      </p>

      <pre v-if="whoamiData" class="json-box">{{ JSON.stringify(whoamiData, null, 2) }}</pre>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { apiRequest } from "../api/client";

const healthData = ref(null);
const whoamiData = ref(null);
const loading = ref(false);
const errorMsg = ref("");

async function refreshAll() {
  loading.value = true;
  errorMsg.value = "";
  try {
    const [h, w] = await Promise.all([
      apiRequest("/api/v1/health"),
      apiRequest("/api/v1/whoami"),
    ]);
    healthData.value = h;
    whoamiData.value = w;
  } catch (err) {
    errorMsg.value = err.message;
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  refreshAll();
});
</script>
