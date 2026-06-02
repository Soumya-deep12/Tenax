/**
 * Tenax — Frontend Application
 *
 * Vanilla JS SPA. No framework, no build step.
 * Communicates with the FastAPI backend via fetch().
 *
 * Security notes (per mandatory-secure-web-skills):
 *   - All user-supplied data is inserted via textContent / setAttribute,
 *     never via innerHTML / outerHTML. (XSS prevention)
 *   - JWT is stored in sessionStorage (cleared when tab closes).
 *     TODO(security): For stricter XSS resilience, migrate to HttpOnly
 *     cookies by having the backend set them on login. That requires
 *     a server-side token exchange endpoint.
 *   - No sensitive data is printed to the console.
 *   - No native alert() / confirm() used — custom toast + DOM modals only.
 */

'use strict';

/* =========================================================
   1. Constants
   ========================================================= */

// Relative URL so the frontend works whether served from FastAPI or a
// local dev server (both on the same origin, no CORS needed when same-host).
// When running from a different origin during development, update this to
// the absolute backend URL, e.g. "http://127.0.0.1:8000".
const API_BASE = '';

const SESSION_KEY = 'wc_token'; // sessionStorage key

/* =========================================================
   2. API Layer
   ========================================================= */

/**
 * Retrieve the stored session token.
 * Returns null when the user is not authenticated.
 * NOTE: sessionStorage is readable by JS on the same origin.
 * TODO(security): Replace with HttpOnly cookie approach in production.
 */
function getToken() {
  return sessionStorage.getItem(SESSION_KEY);
}

function storeToken(token) {
  sessionStorage.setItem(SESSION_KEY, token);
}

function clearToken() {
  sessionStorage.removeItem(SESSION_KEY);
}

/**
 * Central fetch wrapper.
 * @param {string} path  - API path, e.g. "/auth/login"
 * @param {object} opts  - Standard fetch options override
 * @param {boolean} auth - Whether to attach the Bearer token header
 */
async function apiFetch(path, opts = {}, auth = false) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  if (auth) {
    const token = getToken();
    if (!token) throw new Error('Not authenticated');
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...opts, headers });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) { /* ignore parse errors */ }
    throw new Error(detail);
  }

  // 204 No Content
  if (res.status === 204) return null;
  return res.json();
}

/* =========================================================
   3. Auth API
   ========================================================= */

async function apiLoginCompany(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API_BASE}/auth/company/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

async function apiLoginUser(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API_BASE}/auth/user/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

async function apiLoginSuperuser(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API_BASE}/auth/superuser/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

async function apiGetPendingApplications() {
  return apiFetch('/superuser/applications', {}, true);
}

async function apiApproveApplication(id) {
  return apiFetch(`/superuser/applications/${encodeURIComponent(id)}/approve`, { method: 'POST' }, true);
}

async function apiDenyApplication(id) {
  return apiFetch(`/superuser/applications/${encodeURIComponent(id)}/deny`, { method: 'POST' }, true);
}

async function apiGetActiveTenants() {
  return apiFetch('/superuser/tenants', {}, true);
}

async function apiDeleteTenant(id) {
  return apiFetch(`/superuser/tenants/${encodeURIComponent(id)}`, { method: 'DELETE' }, true);
}

async function apiRegisterCompany(name, email, password, tenantType) {
  return apiFetch('/auth/company/register', {
    method: 'POST',
    body: JSON.stringify({ name, email, password, tenant_type: tenantType }),
  });
}

async function apiRegisterUser(name, email, password, roleId) {
  return apiFetch('/auth/user/register', {
    method: 'POST',
    body: JSON.stringify({ full_name: name, email, password, role_id: roleId }),
  }, true); // requires Company JWT
}

async function apiGetRoles() {
  return apiFetch('/roles', {}, true); // requires Company JWT
}

async function apiGetPermissions() {
  return apiFetch('/roles/permissions', {}, true); // requires Company JWT
}

async function apiCreateRole(name, permissionIds) {
  return apiFetch('/roles', {
    method: 'POST',
    body: JSON.stringify({ name, permission_ids: permissionIds }),
  }, true);
}

async function apiUpdateRole(roleId, name, permissionIds) {
  return apiFetch(`/roles/${encodeURIComponent(roleId)}`, {
    method: 'PUT',
    body: JSON.stringify({ name, permission_ids: permissionIds }),
  }, true);
}

async function apiDeleteRole(roleId) {
  return apiFetch(`/roles/${encodeURIComponent(roleId)}`, {
    method: 'DELETE',
  }, true);
}

async function apiGetEmployees() {
  return apiFetch('/employees', {}, true); // requires Company JWT
}


/* =========================================================
   4. Resource API
   ========================================================= */

async function apiGetResources() {
  return apiFetch('/resources/', {}, true);
}

async function apiGetAvailability(resourceId, date) {
  // date: 'YYYY-MM-DD' string
  return apiFetch(`/resources/${encodeURIComponent(resourceId)}/availability?date=${encodeURIComponent(date)}`, {}, true);
}

// Superuser specific resource management
async function apiGetSuperuserResources() {
  return apiFetch('/superuser/resources', {}, true);
}

async function apiCreateSuperuserResource(name, resourceType, capacity) {
  return apiFetch('/superuser/resources', {
    method: 'POST',
    body: JSON.stringify({ name, resource_type: resourceType, capacity: capacity || null }),
  }, true);
}

async function apiUpdateSuperuserResource(resourceId, name, resourceType, capacity) {
  return apiFetch(`/superuser/resources/${encodeURIComponent(resourceId)}`, {
    method: 'PUT',
    body: JSON.stringify({ name, resource_type: resourceType, capacity: capacity || null }),
  }, true);
}

async function apiDeleteSuperuserResource(resourceId) {
  return apiFetch(`/superuser/resources/${encodeURIComponent(resourceId)}`, {
    method: 'DELETE',
  }, true);
}

/* =========================================================
   5. Bookings API
   ========================================================= */

async function apiGetMyBookings() {
  return apiFetch('/bookings/my-bookings', {}, true);
}

async function apiCreateBooking(resourceId, startTime, endTime) {
  return apiFetch('/bookings/', {
    method: 'POST',
    body: JSON.stringify({
      resource_id: resourceId,
      start_time: startTime,
      end_time: endTime,
    }),
  }, true);
}

async function apiCancelBooking(bookingId) {
  return apiFetch(`/bookings/${encodeURIComponent(bookingId)}/cancel`, {
    method: 'PATCH',
  }, true);
}

/* =========================================================
   6. Food API
   ========================================================= */

async function apiGetRestaurants() {
  return apiFetch('/food/restaurants', {}, false);
}

async function apiGetMenu() {
  return apiFetch('/food/menu', {}, false); // Public endpoint
}

async function apiPlaceOrder(items) {
  // items: [{food_item_id, quantity}, ...]
  return apiFetch('/food/orders', {
    method: 'POST',
    body: JSON.stringify({ items }),
  }, true);
}

async function apiCreateMenuItem(name, description, price, isAvailable) {
  return apiFetch('/food/menu', {
    method: 'POST',
    body: JSON.stringify({ name, description, price, is_available: isAvailable }),
  }, true);
}

async function apiUpdateMenuItem(id, data) {
  return apiFetch(`/food/menu/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  }, true);
}

async function apiDeleteMenuItem(id) {
  return apiFetch(`/food/menu/${encodeURIComponent(id)}`, { method: 'DELETE' }, true);
}

/* =========================================================
   7. Toast notifications
   ========================================================= */

let _toastTimer = null;

function showToast(message, type = 'info') {
  const el = document.getElementById('toast');
  if (!el) return;

  el.textContent = ''; // clear safely
  el.textContent = message;
  el.className = `toast toast-${type} visible`;

  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => {
    el.classList.remove('visible');
  }, 3500);
}

/* =========================================================
   8. Safe DOM helpers
   All user data is inserted via textContent / setAttribute.
   innerHTML is used ONLY for hardcoded structural markup (no user data).
   ========================================================= */

/** Creates an element with optional classname and text content. */
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

/** Empties a container safely. */
function clearEl(container) {
  container.replaceChildren();
}

/** Shows a skeleton loading grid */
function renderSkeleton(container, count = 6) {
  clearEl(container);
  for (let i = 0; i < count; i++) {
    const card = el('div', 'card');
    const title = el('div', 'skeleton');
    title.style.height = '14px';
    title.style.width = '60%';
    title.style.marginBottom = '10px';
    const meta = el('div', 'skeleton');
    meta.style.height = '12px';
    meta.style.width = '40%';
    card.appendChild(title);
    card.appendChild(meta);
    container.appendChild(card);
  }
}

/** Formats a date string into a readable local format. */
function formatDate(iso) {
  try {
    return new Date(iso).toLocaleString(undefined, {
      dateStyle: 'medium', timeStyle: 'short',
    });
  } catch (_) { return iso; }
}

/** Returns the CSS class suffix for a booking/order status string. */
function statusClass(status) {
  return 'status-' + (status || '').toLowerCase();
}

/* =========================================================
   9. View: Resources
   ========================================================= */

function renderResourceTypeBadge(type) {
  const badge = el('span', 'badge');
  if (type === 'MEETING_ROOM') {
    badge.classList.add('badge-room');
    badge.textContent = 'Meeting Room';
  } else if (type === 'GAMES_TABLE') {
    badge.classList.add('badge-games');
    badge.textContent = 'Games Table';
  } else {
    badge.textContent = type;
  }
  return badge;
}

async function renderResourcesView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Resources'));
  header.appendChild(el('p', 'view-subtitle', 'Select a resource and book an available time slot.'));
  view.appendChild(header);

  const loaderGrid = el('div', 'card-grid');
  view.appendChild(loaderGrid);
  renderSkeleton(loaderGrid, 4);

  let resources;
  try {
    resources = await apiGetResources();
  } catch (err) {
    clearEl(loaderGrid);
    const empty = el('div', 'empty-state');
    const t = el('div', 'empty-state-title', 'Could not load resources');
    const d = el('p', null, err.message);
    empty.appendChild(t);
    empty.appendChild(d);
    loaderGrid.appendChild(empty);
    return;
  }

  loaderGrid.remove(); // Remove skeleton

  if (resources.length === 0) {
    const empty = el('div', 'empty-state');
    empty.appendChild(el('div', 'empty-state-title', 'No resources found'));
    empty.appendChild(el('p', null, 'Ask your administrator to add resources.'));
    view.appendChild(empty);
    return;
  }

  const meetingRooms = resources.filter(r => r.resource_type === 'MEETING_ROOM');
  const games = resources.filter(r => r.resource_type === 'GAMES_TABLE');

  function renderCategory(titleText, items) {
    if (items.length === 0) return;

    const secTitle = el('h2', null, titleText);
    secTitle.style.fontSize = '18px';
    secTitle.style.marginTop = '24px';
    secTitle.style.marginBottom = '16px';
    view.appendChild(secTitle);

    const grid = el('div', 'card-grid');
    for (const r of items) {
      const card = el('div', 'card');

      const badge = renderResourceTypeBadge(r.resource_type);
      card.appendChild(badge);

      const title = el('h2', 'card-title');
      title.style.marginTop = '10px';
      title.textContent = r.name;
      card.appendChild(title);

      if (r.capacity) {
        const meta = el('p', 'card-meta');
        meta.textContent = `Capacity: ${r.capacity}`;
        card.appendChild(meta);
      }

      const btn = el('button', 'btn-primary btn-full card-action', 'Book this');
      btn.setAttribute('data-resource-id', r.id);
      btn.setAttribute('data-resource-name', r.name);
      btn.addEventListener('click', () => {
        openBookingForm(r.id, r.name);
      });
      card.appendChild(btn);

      grid.appendChild(card);
    }
    view.appendChild(grid);
  }

  renderCategory('Meeting Rooms', meetingRooms);
  renderCategory('Book Games', games);
}

/* =========================================================
   10. Booking panel — date picker + available slot dropdown
   ========================================================= */

/** Returns today's date as YYYY-MM-DD (local timezone). */
function todayString() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function openBookingForm(resourceId, resourceName) {
  // Close any other open panel first
  const existing = document.getElementById('booking-form-panel');
  if (existing) existing.remove();

  const view = document.getElementById('view');
  const panel = el('div', 'panel');
  panel.id = 'booking-form-panel';
  panel.style.marginTop = '28px';

  const panelTitle = el('h2', 'panel-title');
  panelTitle.textContent = `Book: ${resourceName}`;
  panel.appendChild(panelTitle);

  const form = document.createElement('form');
  form.noValidate = true;

  // --- Date picker ---
  const dateGroup = el('div', 'field-group');
  dateGroup.appendChild(el('label', null, 'Date'));
  const dateInput = document.createElement('input');
  dateInput.type = 'date';
  dateInput.id = 'booking-date';
  dateInput.className = 'field-input';
  dateInput.required = true;
  dateInput.value = todayString();
  dateInput.min = todayString();
  dateGroup.appendChild(dateInput);
  form.appendChild(dateGroup);

  // --- Slot dropdown (populated after date is picked) ---
  const slotGroup = el('div', 'field-group');
  slotGroup.appendChild(el('label', null, 'Available time slot'));
  const slotSelect = document.createElement('select');
  slotSelect.id = 'booking-slot';
  slotSelect.className = 'field-input';
  slotSelect.required = true;
  slotGroup.appendChild(slotSelect);
  form.appendChild(slotGroup);

  const slotHint = el('p', null, 'Choose a date to load available slots.');
  slotHint.id = 'slot-hint';
  slotHint.style.fontSize = '12.5px';
  slotHint.style.color = 'var(--text-muted)';
  slotHint.style.marginTop = '-10px';
  slotHint.style.marginBottom = '12px';
  form.appendChild(slotHint);

  const errorEl = el('div', 'form-error');
  errorEl.setAttribute('role', 'alert');
  form.appendChild(errorEl);

  // --- Buttons ---
  const row = el('div');
  row.style.display = 'flex';
  row.style.gap = '10px';
  row.style.marginTop = '4px';

  const submitBtn = el('button', 'btn-primary', 'Confirm Booking');
  submitBtn.type = 'submit';
  submitBtn.id = 'btn-confirm-booking';
  submitBtn.disabled = true; // disabled until a slot is selected
  row.appendChild(submitBtn);

  const cancelBtn = el('button', 'btn-ghost', 'Cancel');
  cancelBtn.type = 'button';
  cancelBtn.addEventListener('click', () => panel.remove());
  row.appendChild(cancelBtn);

  form.appendChild(row);
  panel.appendChild(form);
  view.appendChild(panel);

  // --- Load slots whenever the date changes ---
  async function loadSlots(dateStr) {
    slotSelect.replaceChildren();
    submitBtn.disabled = true;
    slotHint.textContent = 'Loading available slots...';
    errorEl.textContent = '';

    let slots;
    try {
      slots = await apiGetAvailability(resourceId, dateStr);
    } catch (err) {
      slotHint.textContent = 'Could not load slots.';
      return;
    }

    if (slots.length === 0) {
      slotHint.textContent = 'No slots available on this date. Try another day.';
      return;
    }

    slotHint.textContent = `${slots.length} slot${slots.length === 1 ? '' : 's'} available.`;

    for (const slot of slots) {
      const opt = document.createElement('option');
      // Store start/end as data attributes (safe — these come from the server, not user input)
      opt.setAttribute('data-start', slot.start_time);
      opt.setAttribute('data-end', slot.end_time);
      opt.textContent = slot.label;
      slotSelect.appendChild(opt);
    }

    submitBtn.disabled = false;
  }

  dateInput.addEventListener('change', () => {
    if (dateInput.value) loadSlots(dateInput.value);
  });

  // Load slots for today immediately
  loadSlots(dateInput.value);

  // --- Submit ---
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorEl.textContent = '';

    const selectedOpt = slotSelect.options[slotSelect.selectedIndex];
    if (!selectedOpt) {
      errorEl.textContent = 'Please select a time slot.';
      return;
    }

    const startTime = selectedOpt.getAttribute('data-start');
    const endTime = selectedOpt.getAttribute('data-end');

    submitBtn.disabled = true;
    submitBtn.textContent = 'Booking...';

    try {
      await apiCreateBooking(resourceId, startTime, endTime);
      panel.remove();
      showToast('Booking confirmed.', 'success');
    } catch (err) {
      errorEl.textContent = err.message;
      submitBtn.disabled = false;
      submitBtn.textContent = 'Confirm Booking';
    }
  });

  panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* =========================================================
   11. View: My Bookings
   ========================================================= */

async function renderBookingsView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'My Bookings'));
  header.appendChild(el('p', 'view-subtitle', 'All reservations made under your account.'));
  view.appendChild(header);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);

  const loadingRow = el('p', null, 'Loading...');
  loadingRow.style.padding = '20px';
  loadingRow.style.color = 'var(--text-muted)';
  tableWrap.appendChild(loadingRow);

  let bookings;
  try {
    bookings = await apiGetMyBookings();
  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'empty-state', err.message));
    return;
  }

  clearEl(tableWrap);

  if (bookings.length === 0) {
    const empty = el('div', 'empty-state');
    empty.appendChild(el('div', 'empty-state-title', 'No bookings yet'));
    empty.appendChild(el('p', null, 'Go to Resources to make your first booking.'));
    tableWrap.appendChild(empty);
    return;
  }

  const table = document.createElement('table');
  table.className = 'data-table';

  const thead = document.createElement('thead');
  const headerRow = document.createElement('tr');
  for (const col of ['Resource ID', 'Start', 'End', 'Status', 'Actions']) {
    const th = document.createElement('th');
    th.textContent = col;
    headerRow.appendChild(th);
  }
  thead.appendChild(headerRow);
  table.appendChild(thead);

  const tbody = document.createElement('tbody');
  for (const b of bookings) {
    const tr = document.createElement('tr');

    const tdId = document.createElement('td');
    tdId.textContent = b.resource_id.slice(0, 8) + '...';
    tdId.title = b.resource_id;
    tr.appendChild(tdId);

    const tdStart = document.createElement('td');
    tdStart.textContent = formatDate(b.start_time);
    tr.appendChild(tdStart);

    const tdEnd = document.createElement('td');
    tdEnd.textContent = formatDate(b.end_time);
    tr.appendChild(tdEnd);

    const tdStatus = document.createElement('td');
    const pill = el('span', `status-pill ${statusClass(b.status)}`, b.status);
    tdStatus.appendChild(pill);
    tr.appendChild(tdStatus);

    const tdActions = document.createElement('td');
    // Allow cancellation for any confirmed booking
    if (b.status === 'CONFIRMED') {
      const cancelBtn = el('button', 'btn-ghost', 'Cancel');
      cancelBtn.style.padding = '4px 8px';
      cancelBtn.style.fontSize = '12px';
      cancelBtn.addEventListener('click', async () => {
        if (!confirm('Are you sure you want to cancel this booking?')) return;

        cancelBtn.disabled = true;
        cancelBtn.textContent = 'Canceling...';

        try {
          await apiCancelBooking(b.id);
          showToast('Booking cancelled', 'success');
          renderBookingsView(view);
        } catch (err) {
          showToast(err.message, 'error');
          cancelBtn.disabled = false;
          cancelBtn.textContent = 'Cancel';
        }
      });
      tdActions.appendChild(cancelBtn);
    }
    tr.appendChild(tdActions);

    tbody.appendChild(tr);
  }
  table.appendChild(tbody);
  tableWrap.appendChild(table);
}

/* =========================================================
   12. View: Food Menu
   ========================================================= */

// In-memory cart: { [food_item_id]: { name, price, quantity } }
let cart = {};

async function renderMenuView(view, selectedRestaurantId = null) {
  clearEl(view);
  
  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Order Food'));
  header.appendChild(el('p', 'view-subtitle', selectedRestaurantId ? 'Select items and quantities, then place your order.' : 'Select a restaurant to order from.'));
  view.appendChild(header);

  if (!selectedRestaurantId) {
    cart = {}; // Reset cart when returning to restaurant list
    
    const grid = el('div', 'card-grid');
    view.appendChild(grid);
    renderSkeleton(grid, 3);
    
    try {
      const restaurants = await apiGetRestaurants();
      clearEl(grid);
      if (restaurants.length === 0) {
        const empty = el('div', 'empty-state');
        empty.appendChild(el('div', 'empty-state-title', 'No Restaurants Available'));
        empty.appendChild(el('p', null, 'There are currently no approved restaurants.'));
        grid.appendChild(empty);
        return;
      }
      
      for (const r of restaurants) {
        const card = el('div', 'card');
        card.style.cursor = 'pointer';
        card.appendChild(el('div', 'card-title', r.name));
        card.appendChild(el('div', 'card-meta', 'Restaurant Partner'));
        card.addEventListener('click', () => {
          renderMenuView(view, r.id);
        });
        grid.appendChild(card);
      }
    } catch (err) {
      clearEl(grid);
      grid.appendChild(el('p', 'form-error', 'Failed to load restaurants: ' + err.message));
    }
    return;
  }

  // If a restaurant is selected
  const backBtn = el('button', 'btn-ghost');
  backBtn.textContent = '← Back to Restaurants';
  backBtn.style.marginBottom = '24px';
  backBtn.addEventListener('click', () => renderMenuView(view));
  view.appendChild(backBtn);

  const menuGrid = el('div', 'menu-grid');
  menuGrid.id = 'menu-grid';
  view.appendChild(menuGrid);

  renderSkeleton(menuGrid, 6);

  let items;
  try {
    const allItems = await apiGetMenu();
    items = allItems.filter(i => i.restaurant_id === selectedRestaurantId);
  } catch (err) {
    clearEl(menuGrid);
    const empty = el('div', 'empty-state');
    empty.appendChild(el('div', 'empty-state-title', 'Could not load menu'));
    empty.appendChild(el('p', null, err.message));
    menuGrid.appendChild(empty);
    return;
  }

  clearEl(menuGrid);

  if (items.length === 0) {
    const empty = el('div', 'empty-state');
    empty.appendChild(el('div', 'empty-state-title', 'Menu is empty'));
    empty.appendChild(el('p', null, 'No items are currently available for this restaurant.'));
    menuGrid.appendChild(empty);
    return;
  }

  for (const item of items) {
    const card = el('div', 'menu-card');
    card.setAttribute('data-item-id', item.id);

    card.appendChild(el('div', 'menu-card-name', item.name));

    if (item.description) {
      card.appendChild(el('div', 'menu-card-desc', item.description));
    }

    const price = el('div', 'menu-card-price');
    price.textContent = `Rs. ${item.price.toFixed(2)}`;
    card.appendChild(price);

    const stock = el('div', 'menu-card-stock');
    stock.textContent = `Stock: ${item.stock}`;
    if (item.stock === 0) {
      stock.style.color = '#ff4d4f';
      stock.textContent = 'Out of Stock';
      card.style.opacity = '0.6';
    } else {
      stock.style.fontSize = '12px';
      stock.style.color = '#6b7280';
    }
    card.appendChild(stock);

    // Quantity control
    const qtyRow = el('div', 'menu-card-qty');

    const decBtn = el('button', 'qty-btn', '-');
    decBtn.type = 'button';
    decBtn.setAttribute('aria-label', `Decrease quantity for ${item.name}`);

    const qtyDisplay = el('span', 'qty-value', '0');
    qtyDisplay.id = `qty-${item.id}`;

    const incBtn = el('button', 'qty-btn', '+');
    incBtn.type = 'button';
    incBtn.setAttribute('aria-label', `Increase quantity for ${item.name}`);

    incBtn.addEventListener('click', () => {
      if (item.stock === 0) {
        showToast('Out of stock', 'error');
        return;
      }
      if (!cart[item.id]) {
        cart[item.id] = { name: item.name, price: item.price, quantity: 0 };
      }
      if (cart[item.id].quantity >= item.stock) {
        showToast(`Only ${item.stock} left in stock`, 'error');
        return;
      }
      cart[item.id].quantity += 1;
      qtyDisplay.textContent = cart[item.id].quantity;
      card.classList.add('selected');
      updateOrderSummary();
    });

    decBtn.addEventListener('click', () => {
      if (!cart[item.id] || cart[item.id].quantity === 0) return;
      cart[item.id].quantity -= 1;
      qtyDisplay.textContent = cart[item.id].quantity;
      if (cart[item.id].quantity === 0) {
        delete cart[item.id];
        card.classList.remove('selected');
      }
      updateOrderSummary();
    });

    qtyRow.appendChild(decBtn);
    qtyRow.appendChild(qtyDisplay);
    qtyRow.appendChild(incBtn);
    card.appendChild(qtyRow);

    menuGrid.appendChild(card);
  }

  // Order summary section
  const divider = el('div', 'section-divider');
  view.appendChild(divider);

  const summarySection = el('div', null);
  summarySection.id = 'order-summary-section';
  summarySection.style.maxWidth = '420px';
  view.appendChild(summarySection);

  renderOrderSummary(summarySection);
}

function updateOrderSummary() {
  const section = document.getElementById('order-summary-section');
  if (!section) return;
  renderOrderSummary(section);
}

function renderOrderSummary(container) {
  clearEl(container);

  const cartItems = Object.entries(cart);

  if (cartItems.length === 0) {
    const empty = el('p', null, 'Your cart is empty. Select items above.');
    empty.style.color = 'var(--text-muted)';
    empty.style.fontSize = '13px';
    container.appendChild(empty);
    return;
  }

  const summary = el('div', 'order-summary');

  summary.appendChild(el('div', 'order-summary-title', 'Order Summary'));

  let total = 0;
  for (const [, v] of cartItems) {
    const line = el('div', 'summary-line');
    const label = el('span', null);
    label.textContent = `${v.name} x${v.quantity}`;
    const amount = el('span', null);
    const lineTotal = v.price * v.quantity;
    total += lineTotal;
    amount.textContent = `Rs. ${lineTotal.toFixed(2)}`;
    line.appendChild(label);
    line.appendChild(amount);
    summary.appendChild(line);
  }

  const totalRow = el('div', 'summary-total');
  totalRow.appendChild(el('span', null, 'Total'));
  totalRow.appendChild(el('span', null, `Rs. ${total.toFixed(2)}`));
  summary.appendChild(totalRow);

  const errorEl = el('div', 'form-error');
  errorEl.style.marginTop = '8px';
  errorEl.setAttribute('role', 'alert');
  summary.appendChild(errorEl);

  const placeBtn = el('button', 'btn-primary', 'Place Order');
  placeBtn.id = 'btn-place-order';
  placeBtn.style.marginTop = '14px';
  placeBtn.addEventListener('click', async () => {
    errorEl.textContent = '';
    const items = Object.entries(cart).map(([id, v]) => ({
      food_item_id: id,
      quantity: v.quantity,
    }));
    if (items.length === 0) return;

    placeBtn.disabled = true;
    placeBtn.textContent = 'Placing order...';

    try {
      await apiPlaceOrder(items);
      showToast('Order placed successfully.', 'success');
      // Reset
      cart = {};
      renderMenuView(document.getElementById('view'));
    } catch (err) {
      errorEl.textContent = err.message;
      placeBtn.disabled = false;
      placeBtn.textContent = 'Place Order';
    }
  });
  summary.appendChild(placeBtn);

  container.appendChild(summary);
}

/* =========================================================
   13. Navigation / View router
   ========================================================= */

async function renderEmployeesView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Manage Employees'));
  header.appendChild(el('p', 'view-subtitle', 'Add new employees under your company account.'));
  view.appendChild(header);

  const panel = el('div', 'panel');
  panel.style.maxWidth = '480px';

  const form = document.createElement('form');
  form.noValidate = true;

  // --- Full Name ---
  const nameGroup = el('div', 'field-group');
  nameGroup.appendChild(el('label', null, 'Full Name'));
  const nameInput = el('input');
  nameInput.type = 'text';
  nameInput.id = 'emp-name';
  nameInput.placeholder = 'Jane Doe';
  nameInput.required = true;
  nameGroup.appendChild(nameInput);
  form.appendChild(nameGroup);

  // --- Email ---
  const emailGroup = el('div', 'field-group');
  emailGroup.appendChild(el('label', null, 'Employee Email'));
  const emailInput = el('input');
  emailInput.type = 'email';
  emailInput.id = 'emp-email';
  emailInput.placeholder = 'jane.doe@company.com';
  emailInput.required = true;
  emailGroup.appendChild(emailInput);
  form.appendChild(emailGroup);

  // --- Password ---
  const passGroup = el('div', 'field-group');
  passGroup.appendChild(el('label', null, 'Initial Password'));
  const passInput = el('input');
  passInput.type = 'password';
  passInput.id = 'emp-password';
  passInput.placeholder = 'Min. 8 characters';
  passInput.required = true;
  passInput.minLength = 8;
  passGroup.appendChild(passInput);
  form.appendChild(passGroup);

  // --- Role dropdown ---
  const roleGroup = el('div', 'field-group');
  const roleLabel = el('label', null, 'Role');
  roleLabel.setAttribute('for', 'emp-role');
  roleGroup.appendChild(roleLabel);

  const roleSelect = document.createElement('select');
  roleSelect.id = 'emp-role';
  roleSelect.className = 'field-input';
  roleSelect.required = true;

  // Placeholder option
  const placeholderOpt = document.createElement('option');
  placeholderOpt.value = '';
  placeholderOpt.textContent = 'Loading roles...';
  placeholderOpt.disabled = true;
  placeholderOpt.selected = true;
  roleSelect.appendChild(placeholderOpt);
  roleGroup.appendChild(roleSelect);
  form.appendChild(roleGroup);

  const errorEl = el('div', 'form-error');
  errorEl.setAttribute('role', 'alert');
  form.appendChild(errorEl);

  const submitBtn = el('button', 'btn-primary btn-full font-company-btn', 'Add Employee');
  submitBtn.type = 'submit';
  submitBtn.disabled = true; // disabled until roles load
  form.appendChild(submitBtn);

  panel.appendChild(form);
  view.appendChild(panel);

  // --- Fetch and populate roles ---
  try {
    const roles = await apiGetRoles();
    // Remove the loading placeholder
    roleSelect.replaceChildren();

    // Add a blank default prompt
    const defaultOpt = document.createElement('option');
    defaultOpt.value = '';
    defaultOpt.textContent = '— Select a role —';
    defaultOpt.disabled = true;
    defaultOpt.selected = true;
    roleSelect.appendChild(defaultOpt);

    for (const role of roles) {
      const opt = document.createElement('option');
      opt.value = role.id;          // UUID sent to backend
      opt.textContent = role.name;  // Human-readable label
      roleSelect.appendChild(opt);
    }

    submitBtn.disabled = false;
  } catch (err) {
    placeholderOpt.textContent = 'Could not load roles';
    errorEl.textContent = 'Failed to load roles: ' + err.message;
  }

  // --- Submit ---
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorEl.textContent = '';

    const name = nameInput.value.trim();
    const email = emailInput.value.trim();
    const password = passInput.value;
    const roleId = roleSelect.value;

    if (!name || !email || !password) {
      errorEl.textContent = 'All fields are required.';
      return;
    }
    if (password.length < 8) {
      errorEl.textContent = 'Password must be at least 8 characters.';
      return;
    }
    if (!roleId) {
      errorEl.textContent = 'Please select a role for this employee.';
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Adding employee...';

    try {
      await apiRegisterUser(name, email, password, roleId);
      showToast(`Employee ${name} added successfully!`, 'success');
      form.reset();
      // Reset the role dropdown to the default prompt
      roleSelect.selectedIndex = 0;
      renderEmployeesView(view); // Refresh view to show new employee
    } catch (err) {
      errorEl.textContent = err.message;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Add Employee';
    }
  });

  // --- List Employees Section ---
  const divider = el('div', 'section-divider');
  divider.style.marginTop = '40px';
  divider.style.marginBottom = '20px';
  view.appendChild(divider);

  const listHeader = el('h2', null, 'All Employees');
  listHeader.style.marginBottom = '16px';
  listHeader.style.fontSize = '18px';
  view.appendChild(listHeader);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  const loadingRow = el('p', null, 'Loading employees...');
  tableWrap.appendChild(loadingRow);

  try {
    const employees = await apiGetEmployees();
    clearEl(tableWrap);

    if (employees.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No employees found.'));
    } else {
      const table = document.createElement('table');
      table.className = 'data-table';

      const thead = document.createElement('thead');
      const headerRow = document.createElement('tr');
      ['Name', 'Email', 'Role'].forEach(col => {
        const th = document.createElement('th');
        th.textContent = col;
        headerRow.appendChild(th);
      });
      thead.appendChild(headerRow);
      table.appendChild(thead);

      const tbody = document.createElement('tbody');
      for (const emp of employees) {
        const tr = document.createElement('tr');
        tr.appendChild(el('td', null, emp.full_name));
        tr.appendChild(el('td', null, emp.email));
        tr.appendChild(el('td', null, emp.role_name || 'No Role'));
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      tableWrap.appendChild(table);
    }
  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', 'Could not load employees: ' + err.message));
  }
}

async function renderRolesView(view) {
  clearEl(view);

  let editingRoleId = null;

  const header = el('div', 'view-header');
  const viewTitle = el('h1', 'view-title', 'Manage Roles');
  header.appendChild(viewTitle);
  header.appendChild(el('p', 'view-subtitle', 'Create custom roles for your company and assign permissions.'));
  view.appendChild(header);

  const panel = el('div', 'panel');
  panel.style.maxWidth = '480px';

  const form = document.createElement('form');
  form.noValidate = true;

  // Name
  const nameGroup = el('div', 'field-group');
  nameGroup.appendChild(el('label', null, 'Role Name'));
  const nameInput = el('input');
  nameInput.type = 'text';
  nameInput.placeholder = 'e.g., Manager';
  nameInput.required = true;
  nameGroup.appendChild(nameInput);
  form.appendChild(nameGroup);


  // Permissions Checkboxes
  const permGroup = el('div', 'field-group');
  permGroup.appendChild(el('label', null, 'Permissions'));

  const permContainer = el('div');
  permContainer.style.display = 'grid';
  permContainer.style.gridTemplateColumns = 'repeat(auto-fit, minmax(200px, 1fr))';
  permContainer.style.gap = '12px';
  permContainer.style.marginTop = '8px';
  permContainer.textContent = 'Loading permissions...';
  permGroup.appendChild(permContainer);
  form.appendChild(permGroup);

  const errorEl = el('div', 'form-error');
  form.appendChild(errorEl);

  const submitBtn = el('button', 'btn-primary btn-full font-company-btn', 'Create Role');
  submitBtn.type = 'submit';
  submitBtn.disabled = true;
  
  const cancelBtn = el('button', 'btn-ghost btn-full', 'Cancel Edit');
  cancelBtn.type = 'button';
  cancelBtn.style.marginTop = '8px';
  cancelBtn.style.display = 'none';
  
  form.appendChild(submitBtn);
  form.appendChild(cancelBtn);

  panel.appendChild(form);
  view.appendChild(panel);

  function resetForm() {
    editingRoleId = null;
    form.reset();
    viewTitle.textContent = 'Manage Roles';
    submitBtn.textContent = 'Create Role';
    cancelBtn.style.display = 'none';
  }

  cancelBtn.addEventListener('click', resetForm);

  let permissions = [];
  try {
    permissions = await apiGetPermissions();
    clearEl(permContainer);
    if (permissions.length === 0) {
      permContainer.textContent = 'No permissions available.';
    } else {
      permissions.forEach(p => {
        const lbl = document.createElement('label');
        lbl.style.display = 'flex';
        lbl.style.alignItems = 'center';
        lbl.style.gap = '8px';
        lbl.style.fontWeight = 'normal';

        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.value = p.id;
        cb.className = 'perm-checkbox';

        // Format permission name: "order_food" -> "Order Food"
        const formattedName = p.name.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');

        lbl.appendChild(cb);
        lbl.appendChild(document.createTextNode(formattedName));
        permContainer.appendChild(lbl);
      });
      submitBtn.disabled = false;
    }
  } catch (err) {
    permContainer.textContent = 'Could not load permissions.';
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorEl.textContent = '';
    const name = nameInput.value.trim();
    if (!name) return;

    // gather selected permissions
    const selectedPerms = [];
    document.querySelectorAll('.perm-checkbox:checked').forEach(cb => selectedPerms.push(cb.value));

    submitBtn.disabled = true;
    submitBtn.textContent = editingRoleId ? 'Updating role...' : 'Creating role...';

    try {
      if (editingRoleId) {
        await apiUpdateRole(editingRoleId, name, selectedPerms);
        showToast(`Role ${name} updated successfully!`, 'success');
      } else {
        await apiCreateRole(name, selectedPerms);
        showToast(`Role ${name} created successfully!`, 'success');
      }
      resetForm();
      renderRolesView(view); // refresh to show updated list
    } catch (err) {
      errorEl.textContent = err.message;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = editingRoleId ? 'Update Role' : 'Create Role';
    }
  });

  // --- List Roles Section ---
  const divider = el('div', 'section-divider');
  divider.style.marginTop = '40px';
  divider.style.marginBottom = '20px';
  view.appendChild(divider);

  const listHeader = el('h2', null, 'All Roles');
  listHeader.style.marginBottom = '16px';
  listHeader.style.fontSize = '18px';
  view.appendChild(listHeader);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  const loadingRow = el('p', null, 'Loading roles...');
  tableWrap.appendChild(loadingRow);

  try {
    const roles = await apiGetRoles();
    clearEl(tableWrap);

    if (roles.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No roles found.'));
    } else {
      const table = document.createElement('table');
      table.className = 'data-table';

      const thead = document.createElement('thead');
      const headerRow = document.createElement('tr');
      ['Role Name', 'Actions'].forEach(col => {
        const th = document.createElement('th');
        th.textContent = col;
        headerRow.appendChild(th);
      });
      thead.appendChild(headerRow);
      table.appendChild(thead);

      const tbody = document.createElement('tbody');
      for (const r of roles) {
        const tr = document.createElement('tr');
        tr.appendChild(el('td', null, r.name));

        const actionsTd = el('td');
        
        const editBtn = el('button', 'btn-ghost', 'Edit');
        editBtn.style.marginRight = '8px';
        editBtn.addEventListener('click', () => {
          editingRoleId = r.id;
          nameInput.value = r.name;
          
          // Check permissions
          const rolePermIds = r.permissions ? r.permissions.map(p => p.id) : [];
          document.querySelectorAll('.perm-checkbox').forEach(cb => {
            cb.checked = rolePermIds.includes(cb.value);
          });
          
          viewTitle.textContent = 'Edit Role';
          submitBtn.textContent = 'Update Role';
          cancelBtn.style.display = 'block';
          panel.scrollIntoView({ behavior: 'smooth' });
        });
        actionsTd.appendChild(editBtn);

        const delBtn = el('button', 'btn-ghost', 'Delete');
        delBtn.style.color = '#ff4d4f';
        delBtn.addEventListener('click', async () => {
          if (!confirm(`Are you sure you want to delete the role '${r.name}'?`)) return;
          delBtn.disabled = true;
          try {
            await apiDeleteRole(r.id);
            showToast('Role deleted successfully', 'success');
            renderRolesView(view);
          } catch (err) {
            showToast(err.message, 'error');
            delBtn.disabled = false;
          }
        });
        actionsTd.appendChild(delBtn);

        tr.appendChild(actionsTd);
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      tableWrap.appendChild(table);
    }
  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', 'Could not load roles: ' + err.message));
  }
}

/* =========================================================
   13. Superuser Views
   ========================================================= */

async function renderSuperuserApplicationsView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Pending Applications'));
  header.appendChild(el('p', 'view-subtitle', 'Review and approve/deny incoming registrations.'));
  view.appendChild(header);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  tableWrap.appendChild(el('p', null, 'Loading...'));

  try {
    const apps = await apiGetPendingApplications();
    clearEl(tableWrap);

    if (apps.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No pending applications.'));
      return;
    }

    const table = document.createElement('table');
    table.className = 'data-table';
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['Company Name', 'Email', 'Type', 'Actions'].forEach(col => {
      const th = document.createElement('th');
      th.textContent = col;
      headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    for (const app of apps) {
      const tr = document.createElement('tr');
      tr.appendChild(el('td', null, app.name));
      tr.appendChild(el('td', null, app.email));
      tr.appendChild(el('td', null, app.tenant_type));

      const actionTd = document.createElement('td');

      const approveBtn = el('button', 'btn-primary', 'Approve');
      approveBtn.style.padding = '4px 8px';
      approveBtn.style.marginRight = '8px';
      approveBtn.style.fontSize = '12px';
      approveBtn.addEventListener('click', async () => {
        approveBtn.disabled = true;
        try {
          await apiApproveApplication(app.id);
          showToast('Approved ' + app.name, 'success');
          renderSuperuserApplicationsView(view);
        } catch (err) {
          showToast(err.message, 'error');
          approveBtn.disabled = false;
        }
      });
      actionTd.appendChild(approveBtn);

      const denyBtn = el('button', 'btn-ghost', 'Deny');
      denyBtn.style.padding = '4px 8px';
      denyBtn.style.fontSize = '12px';
      denyBtn.addEventListener('click', async () => {
        denyBtn.disabled = true;
        try {
          await apiDenyApplication(app.id);
          showToast('Denied ' + app.name, 'success');
          renderSuperuserApplicationsView(view);
        } catch (err) {
          showToast(err.message, 'error');
          denyBtn.disabled = false;
        }
      });
      actionTd.appendChild(denyBtn);

      tr.appendChild(actionTd);
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    tableWrap.appendChild(table);

  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', err.message));
  }
}

async function renderSuperuserTenantsView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Active Tenants'));
  header.appendChild(el('p', 'view-subtitle', 'All approved businesses currently operating on Tenax.'));
  view.appendChild(header);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  tableWrap.appendChild(el('p', null, 'Loading...'));

  try {
    const tenants = await apiGetActiveTenants();
    clearEl(tableWrap);

    if (tenants.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No active tenants found.'));
      return;
    }

    const table = document.createElement('table');
    table.className = 'data-table';
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['Company Name', 'Email', 'Type', 'Status', 'Actions'].forEach(col => {
      const th = document.createElement('th');
      th.textContent = col;
      headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    for (const t of tenants) {
      const tr = document.createElement('tr');
      tr.appendChild(el('td', null, t.name));
      tr.appendChild(el('td', null, t.email));
      tr.appendChild(el('td', null, t.tenant_type));

      const statusTd = document.createElement('td');
      statusTd.appendChild(el('span', 'status-pill status-confirmed', t.approval_status));
      tr.appendChild(statusTd);

      const actionsTd = document.createElement('td');
      const delBtn = el('button', 'btn-ghost', 'Delete');
      delBtn.style.color = '#ff4d4f';
      delBtn.addEventListener('click', async () => {
        if (!confirm(`Are you sure you want to permanently delete the tenant '${t.name}'? This will destroy all their users, roles, and data.`)) return;
        delBtn.disabled = true;
        delBtn.textContent = 'Deleting...';
        try {
          await apiDeleteTenant(t.id);
          showToast('Tenant deleted successfully.', 'success');
          renderSuperuserTenantsView(view);
        } catch (err) {
          showToast(err.message, 'error');
          delBtn.disabled = false;
          delBtn.textContent = 'Delete';
        }
      });
      actionsTd.appendChild(delBtn);
      tr.appendChild(actionsTd);

      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    tableWrap.appendChild(table);

  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', err.message));
  }
}

async function renderManageMenuView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Manage Menu'));
  header.appendChild(el('p', 'view-subtitle', 'Add, update, or remove food items from your restaurant menu.'));
  view.appendChild(header);

  const panel = el('div', 'panel');
  panel.style.maxWidth = '480px';
  panel.style.marginBottom = '40px';

  const form = document.createElement('form');
  form.noValidate = true;

  // Name
  const nameGroup = el('div', 'field-group');
  nameGroup.appendChild(el('label', null, 'Item Name'));
  const nameInput = el('input');
  nameInput.type = 'text';
  nameInput.required = true;
  nameGroup.appendChild(nameInput);
  form.appendChild(nameGroup);

  // Description
  const descGroup = el('div', 'field-group');
  descGroup.appendChild(el('label', null, 'Description'));
  const descInput = el('input');
  descInput.type = 'text';
  descGroup.appendChild(descInput);
  form.appendChild(descGroup);

  // Price
  const priceGroup = el('div', 'field-group');
  priceGroup.appendChild(el('label', null, 'Price(Rs)'));
  const priceInput = el('input');
  priceInput.type = 'number';
  priceInput.step = '0.01';
  priceInput.required = true;
  priceGroup.appendChild(priceInput);
  form.appendChild(priceGroup);

  // Availability
  const availGroup = el('div', 'field-group');
  const availLbl = document.createElement('label');
  availLbl.style.display = 'flex';
  availLbl.style.alignItems = 'center';
  availLbl.style.gap = '8px';
  const availInput = document.createElement('input');
  availInput.type = 'checkbox';
  availInput.checked = true;
  availLbl.appendChild(availInput);
  availLbl.appendChild(document.createTextNode('Available for ordering'));
  availGroup.appendChild(availLbl);
  form.appendChild(availGroup);

  const errorEl = el('div', 'form-error');
  form.appendChild(errorEl);

  const submitBtn = el('button', 'btn-primary btn-full font-company-btn', 'Add Menu Item');
  submitBtn.type = 'submit';
  form.appendChild(submitBtn);

  panel.appendChild(form);
  view.appendChild(panel);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorEl.textContent = '';

    const name = nameInput.value.trim();
    const desc = descInput.value.trim();
    const price = parseFloat(priceInput.value);
    const isAvail = availInput.checked;

    if (!name || isNaN(price)) {
      errorEl.textContent = 'Name and valid price are required.';
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Adding...';

    try {
      await apiCreateMenuItem(name, desc, price, isAvail);
      showToast('Menu item added successfully', 'success');
      form.reset();
      availInput.checked = true;
    } catch (err) {
      errorEl.textContent = err.message;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Add Menu Item';
    }
  });
}

async function renderCurrentMenuItemsView(view) {
  clearEl(view);

  const header = el('div', 'view-header');
  header.appendChild(el('h1', 'view-title', 'Current Menu Items'));
  header.appendChild(el('p', 'view-subtitle', 'All your food items and their stock status.'));
  view.appendChild(header);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  tableWrap.appendChild(el('p', null, 'Loading items...'));

  try {
    const items = await apiGetMenu();

    clearEl(tableWrap);

    const decoded = getDecodedToken();
    const myCompanyId = decoded.company_id || decoded.sub;

    const myItems = items.filter(i => i.restaurant_id === myCompanyId);

    if (myItems.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No menu items found.'));
      return;
    }

    const table = document.createElement('table');
    table.className = 'data-table';
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['Item Name', 'Price', 'Stock', 'Available', 'Actions'].forEach(col => {
      const th = document.createElement('th');
      th.textContent = col;
      headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    for (const item of myItems) {
      const tr = document.createElement('tr');
      tr.appendChild(el('td', null, item.name));
      tr.appendChild(el('td', null, `Rs. ${item.price.toFixed(2)}`));
      tr.appendChild(el('td', null, item.stock.toString()));
      tr.appendChild(el('td', null, item.is_available ? 'Yes' : 'No'));

      const actionsTd = document.createElement('td');

      const delBtn = el('button', 'btn-ghost', 'Delete');
      delBtn.style.color = '#ff4d4f';
      delBtn.addEventListener('click', async () => {
        if (!confirm(`Delete ${item.name}?`)) return;
        delBtn.disabled = true;
        try {
          await apiDeleteMenuItem(item.id);
          showToast('Item deleted', 'success');
          renderCurrentMenuItemsView(view);
        } catch (err) {
          showToast(err.message, 'error');
          delBtn.disabled = false;
        }
      });
      actionsTd.appendChild(delBtn);

      tr.appendChild(actionsTd);
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    tableWrap.appendChild(table);

  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', err.message));
  }
}

async function renderSuperuserResourcesView(view) {
  clearEl(view);

  let editingResourceId = null;

  const header = el('div', 'view-header');
  const viewTitle = el('h1', 'view-title', 'Manage Resources');
  header.appendChild(viewTitle);
  header.appendChild(el('p', 'view-subtitle', 'Create, edit, and remove bookable resources available to all tenants.'));
  view.appendChild(header);

  const panel = el('div', 'panel');
  panel.style.maxWidth = '480px';
  panel.style.marginBottom = '40px';

  const form = document.createElement('form');
  form.noValidate = true;

  // Name
  const nameGroup = el('div', 'field-group');
  nameGroup.appendChild(el('label', null, 'Resource Name'));
  const nameInput = el('input');
  nameInput.type = 'text';
  nameInput.placeholder = 'e.g., Conference Room A';
  nameInput.required = true;
  nameGroup.appendChild(nameInput);
  form.appendChild(nameGroup);

  // Type
  const typeGroup = el('div', 'field-group');
  typeGroup.appendChild(el('label', null, 'Resource Type'));
  const typeSelect = document.createElement('select');
  typeSelect.className = 'field-input';
  typeSelect.style.background = '#fff';
  typeSelect.style.color = '#111';
  typeSelect.style.border = '1px solid #d1d5db';
  typeSelect.style.height = '44px';
  [['MEETING_ROOM', 'Meeting Room'], ['GAMES_TABLE', 'Games Table']].forEach(([val, label]) => {
    const opt = document.createElement('option');
    opt.value = val;
    opt.textContent = label;
    typeSelect.appendChild(opt);
  });
  typeGroup.appendChild(typeSelect);
  form.appendChild(typeGroup);

  // Capacity
  const capGroup = el('div', 'field-group');
  capGroup.appendChild(el('label', null, 'Capacity (optional)'));
  const capInput = el('input');
  capInput.type = 'number';
  capInput.min = '1';
  capInput.placeholder = 'e.g., 10';
  capGroup.appendChild(capInput);
  form.appendChild(capGroup);

  const errorEl = el('div', 'form-error');
  form.appendChild(errorEl);

  const submitBtn = el('button', 'btn-primary btn-full', 'Create Resource');
  submitBtn.type = 'submit';
  submitBtn.style.background = 'var(--status-confirmed)';
  form.appendChild(submitBtn);

  const cancelBtn = el('button', 'btn-ghost btn-full', 'Cancel Edit');
  cancelBtn.type = 'button';
  cancelBtn.style.marginTop = '8px';
  cancelBtn.style.display = 'none';
  form.appendChild(cancelBtn);

  panel.appendChild(form);
  view.appendChild(panel);

  function resetForm() {
    editingResourceId = null;
    form.reset();
    viewTitle.textContent = 'Manage Resources';
    submitBtn.textContent = 'Create Resource';
    cancelBtn.style.display = 'none';
  }

  cancelBtn.addEventListener('click', resetForm);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorEl.textContent = '';
    const name = nameInput.value.trim();
    if (!name) { errorEl.textContent = 'Name is required.'; return; }
    const resourceType = typeSelect.value;
    const capacity = capInput.value ? parseInt(capInput.value, 10) : null;

    submitBtn.disabled = true;
    submitBtn.textContent = editingResourceId ? 'Saving...' : 'Creating...';

    try {
      if (editingResourceId) {
        await apiUpdateSuperuserResource(editingResourceId, name, resourceType, capacity);
        showToast('Resource updated successfully!', 'success');
      } else {
        await apiCreateSuperuserResource(name, resourceType, capacity);
        showToast('Resource created successfully!', 'success');
      }
      resetForm();
      renderSuperuserResourcesView(view);
    } catch (err) {
      errorEl.textContent = err.message;
      submitBtn.disabled = false;
      submitBtn.textContent = editingResourceId ? 'Save Changes' : 'Create Resource';
    }
  });

  // --- Resources Table ---
  const divider = el('div', 'section-divider');
  divider.style.marginTop = '40px';
  divider.style.marginBottom = '20px';
  view.appendChild(divider);

  const listHeader = el('h2', null, 'All Resources');
  listHeader.style.marginBottom = '16px';
  listHeader.style.fontSize = '18px';
  view.appendChild(listHeader);

  const tableWrap = el('div', 'table-container');
  view.appendChild(tableWrap);
  tableWrap.appendChild(el('p', null, 'Loading resources...'));

  try {
    const resources = await apiGetSuperuserResources();
    clearEl(tableWrap);

    if (resources.length === 0) {
      tableWrap.appendChild(el('p', 'empty-state', 'No resources found. Create one above.'));
    } else {
      const table = document.createElement('table');
      table.className = 'data-table';

      const thead = document.createElement('thead');
      const headerRow = document.createElement('tr');
      ['Name', 'Type', 'Capacity', 'Actions'].forEach(col => {
        const th = document.createElement('th');
        th.textContent = col;
        headerRow.appendChild(th);
      });
      thead.appendChild(headerRow);
      table.appendChild(thead);

      const tbody = document.createElement('tbody');
      for (const r of resources) {
        const tr = document.createElement('tr');
        tr.appendChild(el('td', null, r.name));
        tr.appendChild(el('td', null, r.resource_type.replace('_', ' ')));
        tr.appendChild(el('td', null, r.capacity != null ? String(r.capacity) : '—'));

        const actionsTd = el('td');

        const editBtn = el('button', 'btn-ghost', 'Edit');
        editBtn.style.marginRight = '8px';
        editBtn.addEventListener('click', () => {
          editingResourceId = r.id;
          nameInput.value = r.name;
          typeSelect.value = r.resource_type;
          capInput.value = r.capacity != null ? r.capacity : '';
          viewTitle.textContent = 'Edit Resource';
          submitBtn.textContent = 'Save Changes';
          cancelBtn.style.display = 'block';
          panel.scrollIntoView({ behavior: 'smooth' });
        });
        actionsTd.appendChild(editBtn);

        const delBtn = el('button', 'btn-ghost', 'Delete');
        delBtn.style.color = '#ff4d4f';
        delBtn.addEventListener('click', async () => {
          if (!confirm(`Are you sure you want to permanently delete '${r.name}'?`)) return;
          delBtn.disabled = true;
          delBtn.textContent = 'Deleting...';
          try {
            await apiDeleteSuperuserResource(r.id);
            showToast('Resource deleted.', 'success');
            renderSuperuserResourcesView(view);
          } catch (err) {
            showToast(err.message, 'error');
            delBtn.disabled = false;
            delBtn.textContent = 'Delete';
          }
        });
        actionsTd.appendChild(delBtn);

        tr.appendChild(actionsTd);
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      tableWrap.appendChild(table);
    }
  } catch (err) {
    clearEl(tableWrap);
    tableWrap.appendChild(el('p', 'form-error', err.message));
  }
}

const VIEWS = {
  resources: renderResourcesView,
  bookings: renderBookingsView,
  menu: renderMenuView,
  'manage-menu': renderManageMenuView,
  'current-menu': renderCurrentMenuItemsView,
  employees: renderEmployeesView,
  roles: renderRolesView,
  applications: renderSuperuserApplicationsView,
  tenants: renderSuperuserTenantsView,
  'superuser-resources': renderSuperuserResourcesView,
};

function activateNav(viewName) {
  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.classList.toggle('active', btn.getAttribute('data-view') === viewName);
  });
}

function navigateTo(viewName) {
  const view = document.getElementById('view');
  if (!view) return;
  activateNav(viewName);
  const renderer = VIEWS[viewName];
  if (renderer) renderer(view);
}

/* =========================================================
   14. Auth UI
   ========================================================= */

function getDecodedToken() {
  const token = getToken();
  if (!token) return null;
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function (c) {
      return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));
    return JSON.parse(jsonPayload);
  } catch (_) {
    return null;
  }
}

function showAuthScreen() {
  document.getElementById('auth-screen').classList.remove('hidden');
  document.getElementById('app-shell').classList.add('hidden');

  // Show selector, hide form cards
  document.getElementById('auth-portal-select').classList.remove('hidden');
  document.getElementById('auth-company-card').classList.add('hidden');
  document.getElementById('auth-employee-card').classList.add('hidden');
}

function showAppShell() {
  document.getElementById('auth-screen').classList.add('hidden');
  document.getElementById('app-shell').classList.remove('hidden');

  const decoded = getDecodedToken();
  const navResources = document.getElementById('nav-resources');
  const navBookings = document.getElementById('nav-bookings');
  const navMenu = document.getElementById('nav-menu');
  const navEmployees = document.getElementById('nav-employees');
  const navRoles = document.getElementById('nav-roles');
  const navSuApp = document.getElementById('nav-su-applications');
  const navSuTen = document.getElementById('nav-su-tenants');
  const navSuRes = document.getElementById('nav-su-resources');

  const navManageMenu = document.getElementById('nav-manage-menu');
  const navCurrentMenu = document.getElementById('nav-current-menu');

  if (decoded && decoded.type === 'superuser') {
    navResources.classList.add('hidden');
    navBookings.classList.add('hidden');
    navMenu.classList.add('hidden');
    navEmployees.classList.add('hidden');
    if (navRoles) navRoles.classList.add('hidden');
    if (navSuApp) navSuApp.classList.remove('hidden');
    if (navSuTen) navSuTen.classList.remove('hidden');
    if (navSuRes) navSuRes.classList.remove('hidden');
    if (navManageMenu) navManageMenu.classList.add('hidden');
    if (navCurrentMenu) navCurrentMenu.classList.add('hidden');
    navigateTo('applications');
  } else if (decoded && decoded.type === 'company') {
    navResources.classList.add('hidden');
    navBookings.classList.add('hidden');
    navMenu.classList.add('hidden');
    if (navSuApp) navSuApp.classList.add('hidden');
    if (navSuTen) navSuTen.classList.add('hidden');
    if (navSuRes) navSuRes.classList.add('hidden');

    if (decoded.tenant_type === 'RESTAURANT') {
      navEmployees.classList.add('hidden');
      if (navRoles) navRoles.classList.add('hidden');
      if (navManageMenu) navManageMenu.classList.remove('hidden');
      if (navCurrentMenu) navCurrentMenu.classList.remove('hidden');
      
      navigateTo('current-menu');
    } else {
      navEmployees.classList.remove('hidden');
      if (navRoles) navRoles.classList.remove('hidden');
      if (navManageMenu) navManageMenu.classList.add('hidden');
      if (navCurrentMenu) navCurrentMenu.classList.add('hidden');
      navigateTo('employees');
    }
  } else {
    navResources.classList.remove('hidden');
    navBookings.classList.remove('hidden');
    navMenu.classList.remove('hidden');
    navEmployees.classList.add('hidden');
    if (navRoles) navRoles.classList.add('hidden');
    if (navSuApp) navSuApp.classList.add('hidden');
    if (navSuTen) navSuTen.classList.add('hidden');
    if (navSuRes) navSuRes.classList.add('hidden');
    if (navManageMenu) navManageMenu.classList.add('hidden');

    navigateTo('resources');
  }
}

function setupPortalSelector() {
  const btnSelectSuperuser = document.getElementById('btn-select-superuser');
  const btnSelectCompany = document.getElementById('btn-select-company');
  const btnSelectEmployee = document.getElementById('btn-select-employee');
  const selectScreen = document.getElementById('auth-portal-select');
  const superuserCard = document.getElementById('auth-superuser-card');
  const companyCard = document.getElementById('auth-company-card');
  const employeeCard = document.getElementById('auth-employee-card');

  btnSelectSuperuser.addEventListener('click', () => {
    selectScreen.classList.add('hidden');
    superuserCard.classList.remove('hidden');
  });

  btnSelectCompany.addEventListener('click', () => {
    selectScreen.classList.add('hidden');
    companyCard.classList.remove('hidden');
  });

  btnSelectEmployee.addEventListener('click', () => {
    selectScreen.classList.add('hidden');
    employeeCard.classList.remove('hidden');
  });

  document.querySelectorAll('.btn-back-to-select').forEach(btn => {
    btn.addEventListener('click', () => {
      superuserCard.classList.add('hidden');
      companyCard.classList.add('hidden');
      employeeCard.classList.add('hidden');
      selectScreen.classList.remove('hidden');
    });
  });
}

function setupAuthTabs() {
  // Company Tabs
  const tabCompanyLogin = document.getElementById('tab-company-login');
  const tabCompanyRegister = document.getElementById('tab-company-register');
  const panelCompanyLogin = document.getElementById('panel-company-login');
  const panelCompanyReg = document.getElementById('panel-company-register');

  tabCompanyLogin.addEventListener('click', () => {
    tabCompanyLogin.classList.add('active');
    tabCompanyRegister.classList.remove('active');
    tabCompanyLogin.setAttribute('aria-selected', 'true');
    tabCompanyRegister.setAttribute('aria-selected', 'false');
    panelCompanyLogin.classList.remove('hidden');
    panelCompanyReg.classList.add('hidden');
  });

  tabCompanyRegister.addEventListener('click', () => {
    tabCompanyRegister.classList.add('active');
    tabCompanyLogin.classList.remove('active');
    tabCompanyRegister.setAttribute('aria-selected', 'true');
    tabCompanyLogin.setAttribute('aria-selected', 'false');
    panelCompanyReg.classList.remove('hidden');
    panelCompanyLogin.classList.add('hidden');
  });
}

function setupLoginForm() {
  // Superuser Login Form
  const formSuperuser = document.getElementById('form-superuser-login');
  const errSuperuser = document.getElementById('superuser-login-error');
  const btnSuperuser = document.getElementById('btn-superuser-login-submit');

  formSuperuser.addEventListener('submit', async (e) => {
    e.preventDefault();
    errSuperuser.textContent = '';

    const email = document.getElementById('superuser-login-email').value.trim();
    const password = document.getElementById('superuser-login-password').value;

    if (!email || !password) {
      errSuperuser.textContent = 'Email and password are required.';
      return;
    }

    btnSuperuser.disabled = true;
    btnSuperuser.textContent = 'Signing in...';

    try {
      const data = await apiLoginSuperuser(email, password);
      storeToken(data.access_token);
      showAppShell();
    } catch (err) {
      errSuperuser.textContent = err.message;
    } finally {
      btnSuperuser.disabled = false;
      btnSuperuser.textContent = 'Sign In as Superuser';
    }
  });

  // Company Login Form
  const formCompany = document.getElementById('form-company-login');
  const errCompany = document.getElementById('company-login-error');
  const btnCompany = document.getElementById('btn-company-login-submit');

  formCompany.addEventListener('submit', async (e) => {
    e.preventDefault();
    errCompany.textContent = '';

    const email = document.getElementById('company-login-email').value.trim();
    const password = document.getElementById('company-login-password').value;

    if (!email || !password) {
      errCompany.textContent = 'Email and password are required.';
      return;
    }

    btnCompany.disabled = true;
    btnCompany.textContent = 'Signing in...';

    try {
      const data = await apiLoginCompany(email, password);
      storeToken(data.access_token);
      showAppShell();
    } catch (err) {
      errCompany.textContent = err.message;
    } finally {
      btnCompany.disabled = false;
      btnCompany.textContent = 'Sign In as Company';
    }
  });

  // Employee Login Form
  const formEmployee = document.getElementById('form-employee-login');
  const errEmployee = document.getElementById('employee-login-error');
  const btnEmployee = document.getElementById('btn-employee-login-submit');

  formEmployee.addEventListener('submit', async (e) => {
    e.preventDefault();
    errEmployee.textContent = '';

    const email = document.getElementById('employee-login-email').value.trim();
    const password = document.getElementById('employee-login-password').value;

    if (!email || !password) {
      errEmployee.textContent = 'Email and password are required.';
      return;
    }

    btnEmployee.disabled = true;
    btnEmployee.textContent = 'Signing in...';

    try {
      const data = await apiLoginUser(email, password);
      storeToken(data.access_token);
      showAppShell();
    } catch (err) {
      errEmployee.textContent = err.message;
    } finally {
      btnEmployee.disabled = false;
      btnEmployee.textContent = 'Sign In as Employee';
    }
  });
}

function setupRegisterForm() {
  const step1 = document.getElementById('reg-step-1');
  const step2 = document.getElementById('reg-step-2');
  const btnNext = document.getElementById('btn-next-step');
  const btnPrev = document.getElementById('btn-prev-step');

  const err1 = document.getElementById('company-register-error-1');
  const err2 = document.getElementById('company-register-error-2');

  btnNext.addEventListener('click', () => {
    err1.textContent = '';
    const email = document.getElementById('company-reg-email').value.trim();
    const password = document.getElementById('company-reg-password').value;

    if (!email || !password) {
      err1.textContent = 'Email and password are required.';
      return;
    }
    if (password.length < 8) {
      err1.textContent = 'Password must be at least 8 characters.';
      return;
    }

    step1.classList.add('hidden');
    step2.classList.remove('hidden');
  });

  btnPrev.addEventListener('click', () => {
    step2.classList.add('hidden');
    step1.classList.remove('hidden');
  });

  const formCompany = document.getElementById('form-company-register');
  const btnCompany = document.getElementById('btn-company-register-submit');

  formCompany.addEventListener('submit', async (e) => {
    e.preventDefault();
    err2.textContent = '';

    const name = document.getElementById('company-reg-name').value.trim();
    const email = document.getElementById('company-reg-email').value.trim();
    const password = document.getElementById('company-reg-password').value;
    const type = document.getElementById('company-reg-type').value;

    if (!name || !type) {
      err2.textContent = 'Workspace name is required.';
      return;
    }

    btnCompany.disabled = true;
    btnCompany.textContent = 'Submitting application...';

    try {
      await apiRegisterCompany(name, email, password, type);
      showToast('Application submitted! It is now pending superuser review.', 'success');
      document.getElementById('tab-company-login').click();
      document.getElementById('company-login-email').value = email;
      // Reset flow
      step2.classList.add('hidden');
      step1.classList.remove('hidden');
      formCompany.reset();
      document.getElementById('company-reg-email').value = '';
      document.getElementById('company-reg-password').value = '';
    } catch (err) {
      err2.textContent = err.message;
    } finally {
      btnCompany.disabled = false;
      btnCompany.textContent = 'Create a new workspace';
    }
  });
}

/* =========================================================
   15. Logout
   ========================================================= */

function setupLogout() {
  document.getElementById('btn-logout').addEventListener('click', () => {
    clearToken();
    window.location.reload();
  });
}

/* =========================================================
   16. Sidebar nav wiring
   ========================================================= */

function setupNav() {
  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.addEventListener('click', () => {
      navigateTo(btn.getAttribute('data-view'));
    });
  });
}

/* =========================================================
   17. Boot
   ========================================================= */

document.addEventListener('DOMContentLoaded', () => {
  setupPortalSelector();
  setupAuthTabs();
  setupLoginForm();
  setupRegisterForm();
  setupLogout();
  setupNav();

  if (getToken()) {
    showAppShell();
  } else {
    showAuthScreen();
  }
});

