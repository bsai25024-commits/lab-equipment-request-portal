<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { apiRequest } from "../api/client";
import { authState } from "../stores/auth";

const isAdmin = computed(() => authState.user?.role === "admin");

const form = reactive({
  student_id: "",
  equipment_name: "",
  quantity: 1,
  purpose: "",
});

const creating = ref(false);
const formError = ref("");
const formSuccess = ref("");

const requests = ref([]);
const loadingList = ref(false);
const listError = ref("");
const searchQuery = ref("");
const statusFilter = ref("ALL"); // 'ALL' | 'pending' | 'approved'
const apiConnected = ref(true);

const totalCount = computed(() => requests.value.length);
const pendingCount = computed(
  () => requests.value.filter((r) => (r.status || "").toLowerCase() === "pending").length
);
const approvedCount = computed(
  () => requests.value.filter((r) => (r.status || "").toLowerCase() === "approved").length
);

const filteredRequests = computed(() => {
  return requests.value.filter((item) => {
    const st = (item.status || "").toLowerCase();
    const matchesStatus = statusFilter.value === "ALL" || st === statusFilter.value;
    const q = searchQuery.value.toLowerCase().trim();
    const matchesText =
      !q ||
      (item.equipment_name || "").toLowerCase().includes(q) ||
      (item.purpose || "").toLowerCase().includes(q) ||
      (item.student_id || "").toLowerCase().includes(q);
    return matchesStatus && matchesText;
  });
});

async function checkHealth() {
  try {
    await apiRequest("/api/v1/health");
    apiConnected.value = true;
  } catch {
    apiConnected.value = false;
  }
}

async function loadRequests() {
  loadingList.value = true;
  listError.value = "";
  try {
    const url = isAdmin.value ? "/api/v1/requests" : "/api/v1/requests/my";
    const res = await apiRequest(url);
    requests.value = res.data || [];
    apiConnected.value = true;
  } catch (err) {
    listError.value = err.message;
  } finally {
    loadingList.value = false;
  }
}

async function submitRequest() {
  formError.value = "";
  formSuccess.value = "";
  creating.value = true;
  try {
    const res = await apiRequest("/api/v1/requests", {
      method: "POST",
      body: JSON.stringify({
        student_id: form.student_id,
        equipment_name: form.equipment_name,
        quantity: Number(form.quantity),
        purpose: form.purpose,
      }),
    });
    formSuccess.value = res.message || "Request submitted!";
    form.student_id = "";
    form.equipment_name = "";
    form.quantity = 1;
    form.purpose = "";
    await loadRequests();
  } catch (err) {
    formError.value = err.message;
  } finally {
    creating.value = false;
  }
}

async function setStatus(id, newStatus) {
  listError.value = "";
  try {
    await apiRequest(`/api/v1/requests/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus }),
    });
    await loadRequests();
  } catch (err) {
    listError.value = err.message;
  }
}

async function removeRequest(id) {
  listError.value = "";
  try {
    await apiRequest(`/api/v1/requests/${id}`, {
      method: "DELETE",
    });
    await loadRequests();
  } catch (err) {
    listError.value = err.message;
  }
}

onMounted(() => {
  checkHealth();
  loadRequests();
});
</script>

<template>
  <main class="portal-container">
    <!-- 4-Column KPI Summary Row -->
    <section class="kpi-grid">
      <div class="kpi-card kpi-total">
        <div class="kpi-icon">#</div>
        <div>
          <div style="font-size: 0.8rem; color: #64748b">Total Requests</div>
          <div style="font-size: 1.35rem; font-weight: 700">{{ totalCount }}</div>
          <div style="font-size: 0.75rem; color: #94a3b8">All-time requests</div>
        </div>
      </div>

      <div class="kpi-card kpi-pending">
        <div class="kpi-icon">⏳</div>
        <div>
          <div style="font-size: 0.8rem; color: #64748b">Pending Review</div>
          <div style="font-size: 1.35rem; font-weight: 700">{{ pendingCount }}</div>
          <div style="font-size: 0.75rem; color: #94a3b8">Awaiting approval</div>
        </div>
      </div>

      <div class="kpi-card kpi-approved">
        <div class="kpi-icon">✓</div>
        <div>
          <div style="font-size: 0.8rem; color: #64748b">Approved Requests</div>
          <div style="font-size: 1.35rem; font-weight: 700">{{ approvedCount }}</div>
          <div style="font-size: 0.75rem; color: #94a3b8">Ready for lab pickup</div>
        </div>
      </div>

      <div class="kpi-card kpi-network">
        <div class="kpi-icon">⇄</div>
        <div>
          <div style="font-size: 0.8rem; color: #64748b">System Connection</div>
          <div style="font-size: 1.05rem; font-weight: 700; color: #047857">
            {{ apiConnected ? "● VM2 Connected" : "● Offline" }}
          </div>
          <div style="font-size: 0.75rem; color: #94a3b8">192.168.24.20:8000</div>
        </div>
      </div>
    </section>

    <!-- Two-Column Split Cards -->
    <section class="split-layout">
      <!-- Left Form Card -->
      <div class="card-form">
        <h2 style="margin: 0 0 0.25rem">New Equipment Request</h2>
        <span class="badge-fernet">🔒 Fernet Encrypted (AES-256)</span>

        <p v-if="formError" style="color: #b91c1c; font-size: 0.85rem; margin: 0 0 0.75rem">
          {{ formError }}
        </p>
        <p v-if="formSuccess" style="color: #047857; font-size: 0.85rem; margin: 0 0 0.75rem">
          {{ formSuccess }}
        </p>

        <form @submit.prevent="submitRequest">
          <div class="form-group">
            <label>Student Roll Number / ID</label>
            <input v-model="form.student_id" class="form-input" placeholder="BSAI25024" required />
          </div>
          <div class="form-group">
            <label>Equipment Name</label>
            <input
              v-model="form.equipment_name"
              class="form-input"
              placeholder="Cisco 2960 Switch / Oscilloscope"
              required
            />
          </div>
          <div class="form-group">
            <label>Quantity (1–50)</label>
            <input
              v-model.number="form.quantity"
              type="number"
              min="1"
              max="50"
              class="form-input"
              required
            />
          </div>
          <div class="form-group">
            <label>Lab Purpose &amp; Course Details</label>
            <textarea
              v-model="form.purpose"
              rows="3"
              class="form-input"
              placeholder="Testing VLAN trunking and subnet routing"
              required
            ></textarea>
          </div>
          <button type="submit" class="btn-submit-gradient" :disabled="creating">
            {{ creating ? "Submitting..." : "Submit Request" }}
          </button>
        </form>
      </div>

      <!-- Right Table Card -->
      <div class="card-table">
        <div style="display: flex; justify-content: space-between; align-items: center">
          <div>
            <h2 style="margin: 0">{{ isAdmin ? "All Equipment Requests" : "My Equipment Requests" }}</h2>
            <p style="margin: 0.2rem 0 0; font-size: 0.85rem; color: #64748b">
              Live records fetched from PostgreSQL via FastAPI
            </p>
          </div>
          <button type="button" class="filter-pill" @click="loadRequests">
            {{ loadingList ? "Loading..." : "↻ Refresh" }}
          </button>
        </div>

        <p v-if="listError" style="color: #b91c1c; font-size: 0.85rem; margin: 0.75rem 0 0">
          {{ listError }}
        </p>

        <div class="table-toolbar">
          <input
            v-model="searchQuery"
            class="search-input"
            placeholder="Search by equipment, ID, or purpose..."
          />
          <button
            type="button"
            class="filter-pill"
            :class="{ 'active-all': statusFilter === 'ALL' }"
            @click="statusFilter = 'ALL'"
          >
            All ({{ totalCount }})
          </button>
          <button
            type="button"
            class="filter-pill"
            :class="{ 'active-pending': statusFilter === 'pending' }"
            @click="statusFilter = 'pending'"
          >
            Pending ({{ pendingCount }})
          </button>
          <button
            type="button"
            class="filter-pill"
            :class="{ 'active-approved': statusFilter === 'approved' }"
            @click="statusFilter = 'approved'"
          >
            Approved ({{ approvedCount }})
          </button>
        </div>

        <table class="requests-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Equipment</th>
              <th>Qty</th>
              <th>Student ID (Decrypted)</th>
              <th v-if="isAdmin">Requester</th>
              <th>Purpose</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in filteredRequests" :key="item.id">
              <td><span class="id-pill">#{{ String(item.id).padStart(3, "0") }}</span></td>
              <td><strong>{{ item.equipment_name }}</strong></td>
              <td>{{ item.quantity }}</td>
              <td><code>{{ item.student_id }}</code></td>
              <td v-if="isAdmin">
                <div>{{ item.requester_name || "—" }}</div>
                <small style="color: #64748b">{{ item.requester_email }}</small>
              </td>
              <td>{{ item.purpose }}</td>
              <td>
                <span
                  :class="
                    (item.status || '').toLowerCase() === 'approved'
                      ? 'status-approved'
                      : 'status-pending'
                  "
                >
                  ● {{ item.status }}
                </span>
              </td>
              <td>
                <template v-if="isAdmin">
                  <button
                    v-if="item.status !== 'approved'"
                    type="button"
                    class="filter-pill active-approved"
                    @click="setStatus(item.id, 'approved')"
                  >
                    Approve
                  </button>
                  <button
                    v-if="item.status !== 'rejected'"
                    type="button"
                    class="filter-pill active-pending"
                    @click="setStatus(item.id, 'rejected')"
                  >
                    Reject
                  </button>
                  <button
                    v-if="item.status === 'approved'"
                    type="button"
                    class="filter-pill"
                    @click="setStatus(item.id, 'returned')"
                  >
                    Returned
                  </button>
                  <button
                    type="button"
                    class="btn-cancel"
                    @click="removeRequest(item.id)"
                  >
                    Delete
                  </button>
                </template>
                <template v-else>
                  <button
                    v-if="item.status === 'pending'"
                    type="button"
                    class="btn-cancel"
                    @click="removeRequest(item.id)"
                  >
                    Cancel
                  </button>
                  <span v-else class="badge-locked">🔒 Locked</span>
                </template>
              </td>
            </tr>
            <tr v-if="filteredRequests.length === 0">
              <td :colspan="isAdmin ? 8 : 7" style="text-align: center; color: #64748b; padding: 1.5rem">
                No matching equipment requests found.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>
</template>
