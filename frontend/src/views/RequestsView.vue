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

const stockForm = reactive({
  equipment_name: "",
  total_quantity: 10,
});

const creating = ref(false);
const updatingStock = ref(false);
const formError = ref("");
const formSuccess = ref("");
const stockMessage = ref("");

const requests = ref([]);
const inventory = ref([]);
const loadingList = ref(false);
const listError = ref("");
const searchQuery = ref("");
const statusFilter = ref("ALL"); // 'ALL' | 'pending' | 'approved' | 'returned'
const apiConnected = ref(true);

const totalCount = computed(() => requests.value.length);
const pendingCount = computed(
  () => requests.value.filter((r) => (r.status || "").toLowerCase() === "pending").length
);
const approvedCount = computed(
  () => requests.value.filter((r) => (r.status || "").toLowerCase() === "approved").length
);
const returnedCount = computed(
  () => requests.value.filter((r) => (r.status || "").toLowerCase() === "returned").length
);

// Gap-free chronological display numbering (#001, #002, #003...) even after deletions
const displayIdMap = computed(() => {
  const sorted = [...requests.value].sort((a, b) => a.id - b.id);
  const map = {};
  sorted.forEach((item, idx) => {
    map[item.id] = idx + 1;
  });
  return map;
});

const selectedStockItem = computed(() => {
  const q = form.equipment_name.trim().toLowerCase();
  if (!q) return null;
  return inventory.value.find((i) => i.equipment_name.toLowerCase() === q) || null;
});

const maxSelectableQty = computed(() => {
  if (!selectedStockItem.value) return 10;
  return Math.min(10, Math.max(selectedStockItem.value.available_quantity, 0));
});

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

function statusBadgeClass(status) {
  const st = (status || "").toLowerCase();
  if (st === "approved") return "status-approved";
  if (st === "returned") return "status-returned";
  if (st === "rejected") return "status-rejected";
  return "status-pending";
}

function onEquipmentChange() {
  if (maxSelectableQty.value > 0 && form.quantity > maxSelectableQty.value) {
    form.quantity = maxSelectableQty.value;
  } else if (form.quantity < 1) {
    form.quantity = 1;
  }
}

function clampQuantity() {
  const cap = maxSelectableQty.value > 0 ? maxSelectableQty.value : 10;
  if (form.quantity > cap) form.quantity = cap;
  if (form.quantity < 1) form.quantity = 1;
}

async function checkHealth() {
  try {
    await apiRequest("/api/v1/health");
    apiConnected.value = true;
  } catch {
    apiConnected.value = false;
  }
}

async function loadInventory() {
  try {
    const res = await apiRequest("/api/v1/requests/inventory");
    inventory.value = res.data || [];
  } catch {
    // Ignore if unauthenticated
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

async function refreshAll() {
  await Promise.all([loadRequests(), loadInventory()]);
}

async function submitRequest() {
  formError.value = "";
  formSuccess.value = "";
  clampQuantity();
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
    await refreshAll();
  } catch (err) {
    formError.value = err.message;
  } finally {
    creating.value = false;
  }
}

async function saveStockLimit() {
  stockMessage.value = "";
  listError.value = "";
  updatingStock.value = true;
  try {
    const res = await apiRequest("/api/v1/requests/inventory", {
      method: "PUT",
      body: JSON.stringify({
        equipment_name: stockForm.equipment_name,
        total_quantity: Math.min(10, Math.max(1, Number(stockForm.total_quantity))),
      }),
    });
    stockMessage.value = res.message || "Stock updated.";
    stockForm.equipment_name = "";
    stockForm.total_quantity = 10;
    await loadInventory();
  } catch (err) {
    listError.value = err.message;
  } finally {
    updatingStock.value = false;
  }
}

async function setStatus(id, newStatus) {
  listError.value = "";
  try {
    await apiRequest(`/api/v1/requests/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus }),
    });
    await refreshAll();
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
    await refreshAll();
  } catch (err) {
    listError.value = err.message;
  }
}

onMounted(() => {
  checkHealth();
  refreshAll();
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
          <div style="font-size: 0.8rem; color: #64748b">Currently Checked Out</div>
          <div style="font-size: 1.35rem; font-weight: 700">{{ approvedCount }}</div>
          <div style="font-size: 0.75rem; color: #94a3b8">{{ returnedCount }} returned</div>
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

    <!-- Admin Live Equipment Stock Panel (Only visible to Admins) -->
    <section
      v-if="isAdmin"
      class="card-table"
      style="margin-bottom: 1.5rem; border-top: 4px solid #6366f1"
    >
      <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem">
        <div>
          <h3 style="margin: 0">Lab Equipment Stock Limits (Max 10 Units per Item)</h3>
          <p style="margin: 0.2rem 0 0; font-size: 0.83rem; color: #64748b">
            Counts both approved and pending requests so total active quantity never exceeds 10 at once.
          </p>
        </div>

        <form @submit.prevent="saveStockLimit" style="display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center">
          <input
            v-model="stockForm.equipment_name"
            class="search-input"
            style="min-width: 190px"
            placeholder="Add / update item name..."
            required
          />
          <input
            v-model.number="stockForm.total_quantity"
            type="number"
            min="1"
            max="10"
            class="search-input"
            style="width: 90px; min-width: 90px"
            required
          />
          <button type="submit" class="filter-pill active-all" :disabled="updatingStock">
            {{ updatingStock ? "Saving..." : "+ Set Stock Limit" }}
          </button>
        </form>
      </div>

      <p v-if="stockMessage" style="color: #047857; font-size: 0.83rem; margin: 0.5rem 0 0">
        {{ stockMessage }}
      </p>

      <div style="display: flex; flex-wrap: wrap; gap: 0.6rem; margin-top: 0.9rem">
        <div
          v-for="inv in inventory"
          :key="inv.id"
          style="
            padding: 0.45rem 0.8rem;
            border-radius: 10px;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            font-size: 0.82rem;
          "
        >
          <strong>{{ inv.equipment_name }}:</strong>
          <span
            :style="{
              color: inv.available_quantity === 0 ? '#b91c1c' : '#047857',
              fontWeight: '700',
              marginLeft: '0.35rem',
            }"
          >
            {{ inv.available_quantity }} / {{ inv.total_quantity }} available
          </span>
        </div>
      </div>
    </section>

    <!-- Main Content: Two-Column for Students, Single Full-Width Column for Admins -->
    <section
      class="split-layout"
      :style="isAdmin ? { gridTemplateColumns: '1fr' } : {}"
    >
      <!-- Left Form Card (Students Only — hidden for Admins) -->
      <div v-if="!isAdmin" class="card-form">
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
            <label>Equipment Name (Click to Choose)</label>
            <select
              v-model="form.equipment_name"
              class="form-input"
              style="cursor: pointer; background-color: #ffffff"
              @change="onEquipmentChange"
              required
            >
              <option value="" disabled>-- Click to select available equipment --</option>
              <option
                v-for="inv in inventory"
                :key="inv.id"
                :value="inv.equipment_name"
                :disabled="inv.available_quantity === 0"
              >
                {{ inv.equipment_name }} —
                {{
                  inv.available_quantity === 0
                    ? "Out of stock (0/" + inv.total_quantity + ")"
                    : inv.available_quantity + " of " + inv.total_quantity + " available"
                }}
              </option>
            </select>
            <small
              v-if="selectedStockItem"
              :style="{
                display: 'block',
                marginTop: '0.35rem',
                fontWeight: '600',
                color: selectedStockItem.available_quantity === 0 ? '#b91c1c' : '#047857',
              }"
            >
              Available right now: {{ selectedStockItem.available_quantity }} of {{ selectedStockItem.total_quantity }} unit(s)
            </small>
          </div>

          <div class="form-group">
            <label>Quantity (Max {{ maxSelectableQty }} available)</label>
            <input
              v-model.number="form.quantity"
              type="number"
              min="1"
              :max="maxSelectableQty > 0 ? maxSelectableQty : 10"
              class="form-input"
              @input="clampQuantity"
              @change="clampQuantity"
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

          <button
            type="submit"
            class="btn-submit-gradient"
            :disabled="creating || (selectedStockItem && selectedStockItem.available_quantity === 0)"
          >
            {{ creating ? "Submitting..." : "Submit Request" }}
          </button>
        </form>
      </div>

      <!-- Right / Full-Width Table Card -->
      <div class="card-table">
        <div style="display: flex; justify-content: space-between; align-items: center">
          <div>
            <h2 style="margin: 0">{{ isAdmin ? "Admin Approval & Return Queue" : "My Equipment Requests" }}</h2>
            <p style="margin: 0.2rem 0 0; font-size: 0.85rem; color: #64748b">
              {{
                isAdmin
                  ? "Approve, reject, or confirm returned equipment to release inventory"
                  : "Cancel pending requests or click Return Equipment once finished"
              }}
            </p>
          </div>
          <button type="button" class="filter-pill" @click="refreshAll">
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
          <button
            type="button"
            class="filter-pill"
            :class="{ 'active-all': statusFilter === 'returned' }"
            @click="statusFilter = 'returned'"
          >
            Returned ({{ returnedCount }})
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
              <td><span class="id-pill">#{{ String(displayIdMap[item.id] || item.id).padStart(3, "0") }}</span></td>
              <td><strong>{{ item.equipment_name }}</strong></td>
              <td>{{ item.quantity }}</td>
              <td><code>{{ item.student_id }}</code></td>
              <td v-if="isAdmin">
                <div>{{ item.requester_name || "—" }}</div>
                <small style="color: #64748b">{{ item.requester_email }}</small>
              </td>
              <td>{{ item.purpose }}</td>
              <td>
                <span :class="statusBadgeClass(item.status)">
                  ● {{ item.status }}
                </span>
              </td>
              <td>
                <template v-if="isAdmin">
                  <button
                    v-if="item.status !== 'approved' && item.status !== 'returned'"
                    type="button"
                    class="filter-pill active-approved"
                    @click="setStatus(item.id, 'approved')"
                  >
                    Approve
                  </button>
                  <button
                    v-if="item.status === 'pending'"
                    type="button"
                    class="filter-pill active-pending"
                    @click="setStatus(item.id, 'rejected')"
                  >
                    Reject
                  </button>
                  <button
                    v-if="item.status === 'approved'"
                    type="button"
                    class="btn-return"
                    @click="setStatus(item.id, 'returned')"
                  >
                    Mark Returned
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
                  <button
                    v-else-if="item.status === 'approved'"
                    type="button"
                    class="btn-return"
                    @click="setStatus(item.id, 'returned')"
                  >
                    Return Equipment
                  </button>
                  <span v-else class="badge-locked">✓ Completed</span>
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
