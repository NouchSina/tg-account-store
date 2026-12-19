// d:\tool reg\tg_account_store\webapp\app.js
(() => {
  const tg = window.Telegram ? window.Telegram.WebApp : null;
  if (tg) {
    tg.ready();
    tg.expand();
    try {
      tg.setHeaderColor('#0b0f1a');
      tg.setBackgroundColor('#0b0f1a');
    } catch (_) {}
  }

  // ==================== i18n ====================
  const I18N = {
    km: {
      hero_tag: '⚡ ប្រព័ន្ធស្វ័យប្រវត្តិ 24/7',
      hero_title: 'ទិញគណនី Premium ភ្លាមៗ',
      hero_sub: 'ទូទាត់ភ្លាម ទទួលបានគណនីភ្លាម • ធានាពេញលេញ',
      stat_products: 'ផលិតផល',
      stat_stock: 'ក្នុងស្តុក',
      search_ph: 'ស្វែងរក Netflix, ChatGPT, CapCut...',
      all_accounts: 'គណនីទាំងអស់',
      all_cat: 'ទាំងអស់',
      my_orders: '📦 គណនីដែលបានទិញ',
      refresh: '↻ ផ្ទុកឡើងវិញ',
      current_balance: 'សមតុល្យបច្ចុប្បន្ន',
      total_spent: 'ចំណាយសរុប',
      total_orders: 'ការទិញ',
      topup_title: '💳 បញ្ចូលទឹកប្រាក់ (Top-Up)',
      amount_label: 'ចំនួនទឹកប្រាក់ ($)',
      method_label: 'ជ្រើសរើសវិធីទូទាត់',
      ref_label: 'លេខយោងប្រតិបត្តិការ (Transaction Ref / ID)',
      receipt_label: 'រូបវិក្កយបត្រ (ស្រេចចិត្ត)',
      submit_topup: 'ផ្ញើសំណើបញ្ចូលទឹកប្រាក់',
      topup_history: 'ប្រវត្តិបញ្ចូលទឹកប្រាក់',
      nav_shop: 'ហាង',
      nav_orders: 'គណនីខ្ញុំ',
      nav_wallet: 'កាបូប',
      in_stock: 'សល់',
      out_stock: 'អស់ស្តុក',
      buy_now: 'ទិញឥឡូវនេះ',
      warranty: 'ធានា',
      sold: 'លក់បាន',
      quantity: 'ចំនួន',
      copy: 'ចម្លង',
      copied: 'បានចម្លង!',
      no_orders: 'អ្នកមិនទាន់មានគណនីដែលបានទិញនៅឡើយទេ',
      no_topups: 'មិនទាន់មានប្រវត្តិបញ្ចូលប្រាក់ទេ',
      no_products: 'រកមិនឃើញផលិតផលទេ',
      need_topup: 'សមតុល្យមិនគ្រប់គ្រាន់ — បញ្ចូលទឹកប្រាក់',
    },
    en: {
      hero_tag: '⚡ 24/7 Instant Auto-Delivery',
      hero_title: 'Buy Premium Accounts Instantly',
      hero_sub: 'Instant credential delivery • Full warranty guarantee',
      stat_products: 'Products',
      stat_stock: 'In Stock',
      search_ph: 'Search Netflix, ChatGPT, CapCut...',
      all_accounts: 'All Accounts',
      all_cat: 'All',
      my_orders: '📦 My Purchased Accounts',
      refresh: '↻ Refresh',
      current_balance: 'Current Balance',
      total_spent: 'Total Spent',
      total_orders: 'Orders',
      topup_title: '💳 Top-Up Balance',
      amount_label: 'Amount ($)',
      method_label: 'Payment Method',
      ref_label: 'Transaction Reference / ID',
      receipt_label: 'Payment Receipt (Optional)',
      submit_topup: 'Submit Top-Up Request',
      topup_history: 'Top-Up History',
      nav_shop: 'Shop',
      nav_orders: 'My Orders',
      nav_wallet: 'Wallet',
      in_stock: 'Left',
      out_stock: 'Sold Out',
      buy_now: 'Buy Now',
      warranty: 'Warranty',
      sold: 'Sold',
      quantity: 'Quantity',
      copy: 'Copy',
      copied: 'Copied!',
      no_orders: 'You have not purchased any accounts yet',
      no_topups: 'No top-up history yet',
      no_products: 'No matching products found',
      need_topup: 'Insufficient balance — Top up now',
    },
  };

  // ==================== STATE ====================
  const state = {
    lang: localStorage.getItem('store_lang') || 'km',
    user: null,
    store: { name: 'KH Digital Store', currency: '$' },
    categories: [],
    products: [],
    paymentMethods: [],
    selectedCategory: 0,
    searchQuery: '',
    selectedMethodId: 'aba',
    uploadedReceiptUrl: '',
    orders: [],
    topups: [],
    adminData: null,
    activeProduct: null,
    buyQty: 1,
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
  }

  function haptic(type = 'light') {
    try {
      if (tg && tg.HapticFeedback) {
        if (type === 'success' || type === 'error' || type === 'warning') {
          tg.HapticFeedback.notificationOccurred(type);
        } else {
          tg.HapticFeedback.impactOccurred(type);
        }
      }
    } catch (_) {}
  }

  let toastTimer = null;
  function showToast(msg, duration = 2600) {
    const el = $('#toast');
    el.textContent = msg;
    el.classList.remove('hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add('hidden'), duration);
  }

  function fmtPrice(val) {
    return `${state.store.currency}${Number(val || 0).toFixed(2)}`;
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (_) {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    haptic('light');
    showToast(t('copied'));
  }

  // ==================== API CLIENT ====================
  function authHeaders() {
    const headers = {
      'Content-Type': 'application/json',
      'ngrok-skip-browser-warning': 'true',
    };
    if (tg && tg.initData) {
      headers['X-Telegram-Init-Data'] = tg.initData;
    }
    return headers;
  }

  async function api(path, options = {}) {
    const res = await fetch(path, {
      ...options,
      headers: { ...authHeaders(), ...(options.headers || {}) },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Request failed (${res.status})`);
    }
    return data;
  }

  // ==================== I18N APPLY ====================
  function applyI18n() {
    $('#langToggle').textContent = state.lang.toUpperCase();
    $$('[data-i18n]').forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    $$('[data-i18n-placeholder]').forEach((el) => {
      el.placeholder = t(el.dataset.i18nPlaceholder);
    });
    renderCategories();
    renderProducts();
    renderPaymentMethods();
  }

  // ==================== BOOTSTRAP ====================
  async function loadBootstrap() {
    const data = await api('/api/store/bootstrap');
    state.user = data.user;
    state.store = data.store;
    state.categories = data.categories;
    state.products = data.products;
    state.paymentMethods = data.payment_methods;

    if (state.paymentMethods.length && !state.paymentMethods.find((m) => m.id === state.selectedMethodId)) {
      state.selectedMethodId = state.paymentMethods[0].id;
    }

    renderHeader();
    renderCategories();
    renderProducts();
    renderPaymentMethods();
    renderWalletSummary();

    if (state.user.is_admin) {
      $('#navAdminBtn').classList.remove('hidden');
      loadAdminDashboard(true);
    }
  }

  function renderHeader() {
    const u = state.user;
    if (!u) return;
    $('#storeName').textContent = state.store.name;
    const displayName = u.first_name || u.username || `ID ${u.tg_id}`;
    $('#userGreeting').textContent = u.username ? `@${u.username}` : displayName;
    $('#userAvatar').textContent = (displayName[0] || 'U').toUpperCase();
    $('#headerBalance').textContent = fmtPrice(u.balance);

    $('#statProducts').textContent = state.products.length;
    const totalStock = state.products.reduce((acc, p) => acc + Number(p.stock_count || 0), 0);
    $('#statStock').textContent = totalStock;
  }

  function renderWalletSummary() {
    if (!state.user) return;
    $('#walletBalance').textContent = fmtPrice(state.user.balance);
    $('#walletSpent').textContent = fmtPrice(state.user.total_spent);
    $('#walletOrders').textContent = state.user.order_count || 0;
  }

  // ==================== SHOP RENDER ====================
  function renderCategories() {
    const strip = $('#categoryStrip');
    const chips = [
      `<button class="cat-chip ${state.selectedCategory === 0 ? 'active' : ''}" data-cat="0">✨ ${t('all_cat')}</button>`,
      ...state.categories.map((c) => {
        const label = state.lang === 'km' ? c.name_kh : c.name_en;
        return `<button class="cat-chip ${state.selectedCategory === c.id ? 'active' : ''}" data-cat="${c.id}">${escapeHtml(c.icon)} ${escapeHtml(label)}</button>`;
      }),
    ];
    strip.innerHTML = chips.join('');
    strip.querySelectorAll('.cat-chip').forEach((btn) => {
      btn.addEventListener('click', () => {
        haptic('light');
        state.selectedCategory = Number(btn.dataset.cat);
        renderCategories();
        renderProducts();
      });
    });
  }

  function renderProducts() {
    const grid = $('#productGrid');
    const q = state.searchQuery.trim().toLowerCase();
    const filtered = state.products.filter((p) => {
      if (state.selectedCategory !== 0 && p.category_id !== state.selectedCategory) return false;
      if (q) {
        const hay = `${p.name} ${p.short_desc} ${p.description} ${p.category_name_en} ${p.category_name_kh}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $('#catalogCount').textContent = filtered.length;
    if (!filtered.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column: 1 / -1;"><div class="empty-icon">🔎</div><div>${t('no_products')}</div></div>`;
      return;
    }

    grid.innerHTML = filtered
      .map((p) => {
        const inStock = Number(p.stock_count) > 0;
        return `
        <div class="product-card" data-pid="${p.id}">
          <div>
            <div class="prod-top">
              <div class="prod-icon" style="border-color: ${escapeHtml(p.accent_color)}44; background: ${escapeHtml(p.accent_color)}18;">
                ${escapeHtml(p.icon)}
              </div>
              ${p.badge ? `<span class="prod-badge">${escapeHtml(p.badge)}</span>` : ''}
            </div>
            <div class="prod-name">${escapeHtml(p.name)}</div>
            <div class="prod-short">${escapeHtml(p.short_desc)}</div>
          </div>
          <div class="prod-footer">
            <div class="price-block">
              <span class="price-now">${fmtPrice(p.price)}</span>
              ${Number(p.old_price) > Number(p.price) ? `<span class="price-old">${fmtPrice(p.old_price)}</span>` : ''}
            </div>
            <span class="stock-pill ${inStock ? '' : 'out'}">
              ${inStock ? `${t('in_stock')} ${p.stock_count}` : t('out_stock')}
            </span>
          </div>
        </div>`;
      })
      .join('');

    grid.querySelectorAll('.product-card').forEach((card) => {
      card.addEventListener('click', () => {
        haptic('light');
        const pid = Number(card.dataset.pid);
        const prod = state.products.find((x) => x.id === pid);
        if (prod) openProductModal(prod);
      });
    });
  }

  // ==================== PRODUCT DETAIL & PURCHASE ====================
  function openProductModal(prod) {
    state.activeProduct = prod;
    state.buyQty = 1;
    renderProductModal();
    $('#productModal').classList.remove('hidden');
  }

  function renderProductModal() {
    const p = state.activeProduct;
    if (!p) return;
    const stock = Number(p.stock_count || 0);
    const total = Number(p.price) * state.buyQty;
    const canAfford = state.user && Number(state.user.balance) >= total;

    $('#productModalBody').innerHTML = `
      <div style="display:flex; align-items:center; gap:12px; margin-bottom:12px;">
        <div class="prod-icon" style="width:52px;height:52px;font-size:28px;border-color:${escapeHtml(p.accent_color)}55;background:${escapeHtml(p.accent_color)}22;">
          ${escapeHtml(p.icon)}
        </div>
        <div style="flex:1;">
          <div style="font-size:16px;font-weight:700;">${escapeHtml(p.name)}</div>
          <div style="font-size:12px;color:var(--text-muted);">${escapeHtml(p.short_desc)}</div>
        </div>
      </div>

      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
        <span class="status-pill status-completed">🛡️ ${t('warranty')}: ${escapeHtml(p.warranty)}</span>
        <span class="status-pill ${stock > 0 ? 'status-approved' : 'status-rejected'}">📦 ${stock > 0 ? `${t('in_stock')}: ${stock}` : t('out_stock')}</span>
        <span class="status-pill" style="background:rgba(255,255,255,0.08);color:var(--text-muted);">🔥 ${t('sold')}: ${p.sold_count}</span>
      </div>

      <div class="card-panel" style="font-size:13px; color:#cbd5e1; margin-bottom:10px;">
        ${escapeHtml(p.description || p.short_desc)}
      </div>

      <div class="qty-bar">
        <div>
          <div style="font-size:11px;color:var(--text-muted);">${t('quantity')}</div>
          <div style="font-size:17px;font-weight:800;color:#34d399;">${fmtPrice(total)}</div>
        </div>
        <div class="qty-controls">
          <button class="qty-btn" id="qtyMinus">−</button>
          <strong style="min-width:22px;text-align:center;font-size:15px;">${state.buyQty}</strong>
          <button class="qty-btn" id="qtyPlus">+</button>
        </div>
      </div>

      <div class="modal-actions">
        <button class="btn-secondary" id="closeProdModalBtn">✕</button>
        ${
          stock === 0
            ? `<button class="btn-primary flex-1" disabled>${t('out_stock')}</button>`
            : canAfford
            ? `<button class="btn-primary flex-1" id="confirmBuyBtn">⚡ ${t('buy_now')} (${fmtPrice(total)})</button>`
            : `<button class="btn-primary flex-1" id="goTopupFromModalBtn">💳 ${t('need_topup')}</button>`
        }
      </div>
    `;

    $('#closeProdModalBtn').onclick = () => $('#productModal').classList.add('hidden');
    $('#qtyMinus').onclick = () => {
      if (state.buyQty > 1) {
        state.buyQty -= 1;
        haptic('light');
        renderProductModal();
      }
    };
    $('#qtyPlus').onclick = () => {
      if (state.buyQty < Math.min(stock, 20)) {
        state.buyQty += 1;
        haptic('light');
        renderProductModal();
      }
    };

    const goTopup = $('#goTopupFromModalBtn');
    if (goTopup) {
      goTopup.onclick = () => {
        $('#productModal').classList.add('hidden');
        switchView('wallet');
      };
    }

    const buyBtn = $('#confirmBuyBtn');
    if (buyBtn) {
      buyBtn.onclick = async () => {
        buyBtn.disabled = true;
        buyBtn.textContent = '⏳ Processing...';
        try {
          const order = await api('/api/orders/purchase', {
            method: 'POST',
            body: JSON.stringify({ product_id: p.id, quantity: state.buyQty }),
          });
          haptic('success');
          $('#productModal').classList.add('hidden');
          showOrderSuccessModal(order);
          await loadBootstrap();
        } catch (err) {
          haptic('error');
          showToast(err.message);
          buyBtn.disabled = false;
          renderProductModal();
        }
      };
    }
  }

  function showOrderSuccessModal(order) {
    const allCreds = order.accounts.map((a) => a.credentials).join('\n');
    $('#orderSuccessBody').innerHTML = `
      <div style="text-align:center; margin-bottom:14px;">
        <div style="font-size:40px;">🎉</div>
        <h3 style="font-size:18px;font-weight:800;margin-top:4px;">ទិញជោគជ័យ! (Order Completed)</h3>
        <div class="order-code">${escapeHtml(order.order_code)} • ${escapeHtml(order.product_name)} x${order.quantity}</div>
      </div>

      ${order.accounts
        .map(
          (acc, idx) => `
        <div class="cred-box">
          <div class="cred-row">
            <span class="mono-text">#${idx + 1} ${escapeHtml(acc.credentials)}</span>
            <button class="btn-sm btn-copy" data-copy="${escapeHtml(acc.credentials)}">${t('copy')}</button>
          </div>
          ${acc.extra_note ? `<div class="cred-note">📝 ${escapeHtml(acc.extra_note)}</div>` : ''}
        </div>`
        )
        .join('')}

      <div class="modal-actions">
        <button class="btn-secondary" id="copyAllCredsBtn">📋 Copy All</button>
        <button class="btn-primary flex-1" id="closeSuccessModalBtn">រួចរាល់ (Done)</button>
      </div>
    `;

    $('#orderSuccessModal').classList.remove('hidden');
    $('#orderSuccessBody').querySelectorAll('[data-copy]').forEach((b) => {
      b.onclick = () => copyText(b.dataset.copy);
    });
    $('#copyAllCredsBtn').onclick = () => copyText(allCreds);
    $('#closeSuccessModalBtn').onclick = () => {
      $('#orderSuccessModal').classList.add('hidden');
      switchView('orders');
    };
  }

  // ==================== ORDERS VIEW ====================
  async function loadMyOrders() {
    const data = await api('/api/orders/my');
    state.orders = data.orders || [];
    const list = $('#ordersList');
    if (!state.orders.length) {
      list.innerHTML = `<div class="empty-state"><div class="empty-icon">📦</div><div>${t('no_orders')}</div></div>`;
      return;
    }

    list.innerHTML = state.orders
      .map(
        (o) => `
      <div class="order-card">
        <div class="order-head">
          <div>
            <div style="font-weight:700;font-size:14px;">${escapeHtml(o.product_name)} × ${o.quantity}</div>
            <div class="order-code">${escapeHtml(o.order_code)} • ${escapeHtml(o.created_at)}</div>
          </div>
          <div style="text-align:right;">
            <div style="font-weight:800;color:#34d399;">${fmtPrice(o.total_price)}</div>
            <span class="status-pill status-${escapeHtml(o.status)}">${escapeHtml(o.status)}</span>
          </div>
        </div>
        ${(o.accounts || [])
          .map(
            (acc) => `
          <div class="cred-box">
            <div class="cred-row">
              <span class="mono-text">${escapeHtml(acc.credentials)}</span>
              <button class="btn-sm btn-copy" data-copy="${escapeHtml(acc.credentials)}">${t('copy')}</button>
            </div>
            ${acc.extra_note ? `<div class="cred-note">📝 ${escapeHtml(acc.extra_note)}</div>` : ''}
          </div>`
          )
          .join('')}
      </div>`
      )
      .join('');

    list.querySelectorAll('[data-copy]').forEach((b) => {
      b.onclick = () => copyText(b.dataset.copy);
    });
  }

  // ==================== WALLET & TOPUP ====================
  function renderPaymentMethods() {
    const list = $('#paymentMethodList');
    if (!state.paymentMethods.length) return;

    list.innerHTML = state.paymentMethods
      .map(
        (m) => `
      <div class="method-card ${m.id === state.selectedMethodId ? 'active' : ''}" data-mid="${m.id}">
        <div>
          <div style="font-weight:700;font-size:13px;">${escapeHtml(m.name)}</div>
          <div style="font-size:11px;color:var(--text-muted);">${escapeHtml(m.account_name)}</div>
        </div>
        <span class="method-badge">${escapeHtml(m.badge)}</span>
      </div>`
      )
      .join('');

    list.querySelectorAll('.method-card').forEach((card) => {
      card.onclick = () => {
        haptic('light');
        state.selectedMethodId = card.dataset.mid;
        renderPaymentMethods();
      };
    });

    const selected = state.paymentMethods.find((m) => m.id === state.selectedMethodId) || state.paymentMethods[0];
    const note = state.lang === 'km' ? selected.note_kh : selected.note_en;
    $('#selectedPayInfo').innerHTML = `
      <div style="color:#a5b4fc;font-weight:700;">${escapeHtml(selected.name)} — ${escapeHtml(selected.account_name)}</div>
      <div style="font-size:11.5px;color:var(--text-muted);margin-top:2px;">${escapeHtml(note)}</div>
      <div class="pay-acc-row">
        <span class="mono-text">${escapeHtml(selected.account_number)}</span>
        <button class="btn-sm btn-copy" id="copyPayAccBtn">${t('copy')}</button>
      </div>
    `;
    $('#copyPayAccBtn').onclick = () => copyText(selected.account_number);
  }

  async function loadMyTopups() {
    const data = await api('/api/topups/my');
    state.topups = data.topups || [];
    const list = $('#topupHistoryList');
    if (!state.topups.length) {
      list.innerHTML = `<div class="empty-state"><div class="empty-icon">💳</div><div>${t('no_topups')}</div></div>`;
      return;
    }

    list.innerHTML = state.topups
      .map(
        (tp) => `
      <div class="order-card">
        <div class="order-head" style="margin-bottom:0;">
          <div>
            <div style="font-weight:700;">+${fmtPrice(tp.amount)} • ${escapeHtml(tp.method.toUpperCase())}</div>
            <div class="order-code">${escapeHtml(tp.topup_code)} • Ref: ${escapeHtml(tp.reference_no)}</div>
            <div style="font-size:11px;color:var(--text-muted);margin-top:2px;">${escapeHtml(tp.created_at)}</div>
          </div>
          <span class="status-pill status-${escapeHtml(tp.status)}">${escapeHtml(tp.status)}</span>
        </div>
      </div>`
      )
      .join('');
  }

  // ==================== ADMIN PANEL ====================
  async function loadAdminDashboard(silent = false) {
    try {
      const data = await api('/api/admin/dashboard');
      state.adminData = data;
      const pending = Number(data.stats.pending_topups || 0);
      const badge = $('#adminPendingBadge');
      if (pending > 0) {
        badge.textContent = pending;
        badge.classList.remove('hidden');
      } else {
        badge.classList.add('hidden');
      }
      if (!silent) renderAdminDashboard();
    } catch (err) {
      if (!silent) showToast(err.message);
    }
  }

  function renderAdminDashboard() {
    const d = state.adminData;
    if (!d) return;

    $('#adminKpiGrid').innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Revenue</div><div class="kpi-val" style="color:#34d399;">${fmtPrice(d.stats.total_revenue)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Orders</div><div class="kpi-val">${d.stats.total_orders}</div></div>
      <div class="kpi-card"><div class="kpi-label">Pending Top-Ups</div><div class="kpi-val" style="color:#fcd34d;">${d.stats.pending_topups}</div></div>
      <div class="kpi-card"><div class="kpi-label">Available Stock</div><div class="kpi-val" style="color:#67e8f9;">${d.stats.available_stock}</div></div>
    `;

    // Top-ups list
    const topupList = $('#adminTopupsList');
    if (!d.topups.length) {
      topupList.innerHTML = `<div class="empty-state">No top-up requests yet</div>`;
    } else {
      topupList.innerHTML = d.topups
        .map(
          (tp) => `
        <div class="order-card">
          <div class="order-head" style="margin-bottom:4px;">
            <div>
              <div style="font-weight:700;">+${fmtPrice(tp.amount)} (${escapeHtml(tp.method.toUpperCase())})</div>
              <div class="order-code">${escapeHtml(tp.topup_code)} • Ref: ${escapeHtml(tp.reference_no)}</div>
              <div style="font-size:11.5px;color:var(--text-muted);">User: ${escapeHtml(tp.first_name || '')} (@${escapeHtml(tp.username || tp.tg_id)})</div>
            </div>
            <span class="status-pill status-${escapeHtml(tp.status)}">${escapeHtml(tp.status)}</span>
          </div>
          ${tp.receipt_url ? `<a href="${escapeHtml(tp.receipt_url)}" target="_blank" style="font-size:12px;color:#67e8f9;">🖼️ View Receipt</a>` : ''}
          ${
            tp.status === 'pending'
              ? `<div class="admin-row-actions">
                  <button class="btn-sm btn-success" data-approve="${tp.id}">✅ Approve</button>
                  <button class="btn-sm btn-danger" data-reject="${tp.id}">❌ Reject</button>
                </div>`
              : ''
          }
        </div>`
        )
        .join('');

      topupList.querySelectorAll('[data-approve]').forEach((b) => {
        b.onclick = async () => {
          try {
            await api(`/api/admin/topups/${b.dataset.approve}/approve`, { method: 'POST', body: JSON.stringify({}) });
            haptic('success');
            showToast('Top-up Approved!');
            await loadAdminDashboard();
            await loadBootstrap();
          } catch (e) {
            showToast(e.message);
          }
        };
      });
      topupList.querySelectorAll('[data-reject]').forEach((b) => {
        b.onclick = async () => {
          try {
            await api(`/api/admin/topups/${b.dataset.reject}/reject`, { method: 'POST', body: JSON.stringify({}) });
            haptic('warning');
            showToast('Top-up Rejected');
            await loadAdminDashboard();
          } catch (e) {
            showToast(e.message);
          }
        };
      });
    }

    // Products list
    const prodList = $('#adminProductsList');
    prodList.innerHTML = d.products
      .map(
        (p) => `
      <div class="order-card">
        <div class="order-head" style="margin-bottom:4px;">
          <div>
            <div style="font-weight:700;">${escapeHtml(p.icon)} ${escapeHtml(p.name)}</div>
            <div style="font-size:12px;color:var(--text-muted);">${fmtPrice(p.price)} • Stock: ${p.stock_count} • Sold: ${p.sold_count}</div>
          </div>
          <span class="status-pill ${p.is_active ? 'status-approved' : 'status-rejected'}">${p.is_active ? 'ON' : 'OFF'}</span>
        </div>
        <div class="admin-row-actions">
          <button class="btn-sm btn-copy" data-edit-prod="${p.id}">✏️ Edit</button>
          <button class="btn-sm btn-danger" data-del-prod="${p.id}">🗑️ Delete</button>
        </div>
      </div>`
      )
      .join('');

    prodList.querySelectorAll('[data-edit-prod]').forEach((b) => {
      b.onclick = () => {
        const prod = d.products.find((x) => x.id === Number(b.dataset.editProd));
        if (prod) openAdminProductModal(prod);
      };
    });
    prodList.querySelectorAll('[data-del-prod]').forEach((b) => {
      b.onclick = async () => {
        if (!confirm('Delete this product and its stock?')) return;
        await api(`/api/admin/products/${b.dataset.delProd}`, { method: 'DELETE' });
        showToast('Product deleted');
        await loadAdminDashboard();
        await loadBootstrap();
      };
    });

    // Stock product selector
    const sel = $('#stockProductSelect');
    const prevVal = sel.value;
    sel.innerHTML = d.products
      .map((p) => `<option value="${p.id}">${escapeHtml(p.icon)} ${escapeHtml(p.name)} (Stock: ${p.stock_count})</option>`)
      .join('');
    if (prevVal && d.products.some((p) => String(p.id) === prevVal)) {
      sel.value = prevVal;
    }
    if (sel.value) loadAdminStockItems(Number(sel.value));

    // Users list
    const userList = $('#adminUsersList');
    userList.innerHTML = d.users
      .map(
        (u) => `
      <div class="order-card">
        <div class="order-head" style="margin-bottom:6px;">
          <div>
            <div style="font-weight:700;">${escapeHtml(u.first_name || 'User')} ${u.username ? `(@${escapeHtml(u.username)})` : ''}</div>
            <div class="order-code">ID: ${u.tg_id} • Orders: ${u.order_count}</div>
          </div>
          <div style="font-weight:800;color:#34d399;">${fmtPrice(u.balance)}</div>
        </div>
        <div class="admin-row-actions">
          <button class="btn-sm btn-success" data-add-bal="${u.tg_id}" data-delta="5">+$5</button>
          <button class="btn-sm btn-success" data-add-bal="${u.tg_id}" data-delta="10">+$10</button>
          <button class="btn-sm btn-danger" data-add-bal="${u.tg_id}" data-delta="-5">-$5</button>
        </div>
      </div>`
      )
      .join('');

    userList.querySelectorAll('[data-add-bal]').forEach((b) => {
      b.onclick = async () => {
        await api(`/api/admin/users/${b.dataset.addBal}/balance`, {
          method: 'POST',
          body: JSON.stringify({ delta: Number(b.dataset.delta) }),
        });
        showToast('Balance updated');
        await loadAdminDashboard();
        await loadBootstrap();
      };
    });
  }

  async function loadAdminStockItems(productId) {
    const data = await api(`/api/admin/stock/${productId}`);
    const items = data.items || [];
    $('#currentStockCount').textContent = items.length;
    const container = $('#adminStockItems');
    if (!items.length) {
      container.innerHTML = `<div class="empty-state">No available stock for this product</div>`;
      return;
    }
    container.innerHTML = items
      .map(
        (it) => `
      <div class="cred-box" style="margin-top:0;">
        <div class="cred-row">
          <span class="mono-text">${escapeHtml(it.credentials)}</span>
          <button class="btn-sm btn-danger" data-del-stock="${it.id}">✕</button>
        </div>
        ${it.extra_note ? `<div class="cred-note">${escapeHtml(it.extra_note)}</div>` : ''}
      </div>`
      )
      .join('');

    container.querySelectorAll('[data-del-stock]').forEach((b) => {
      b.onclick = async () => {
        await api(`/api/admin/stock/${b.dataset.delStock}`, { method: 'DELETE' });
        showToast('Stock item removed');
        await loadAdminStockItems(productId);
        await loadBootstrap();
      };
    });
  }

  function openAdminProductModal(prod = null) {
    const cats = state.adminData ? state.adminData.categories : state.categories;
    $('#prodCategory').innerHTML = cats
      .map((c) => `<option value="${c.id}">${escapeHtml(c.icon)} ${escapeHtml(c.name_kh)} (${escapeHtml(c.name_en)})</option>`)
      .join('');

    if (prod) {
      $('#adminProdModalTitle').textContent = 'កែប្រែផលិតផល (Edit Product)';
      $('#prodEditId').value = prod.id;
      $('#prodName').value = prod.name;
      $('#prodIcon').value = prod.icon;
      $('#prodCategory').value = prod.category_id;
      $('#prodBadge').value = prod.badge || '';
      $('#prodPrice').value = prod.price;
      $('#prodOldPrice').value = prod.old_price || 0;
      $('#prodWarranty').value = prod.warranty || '30 Days';
      $('#prodShortDesc').value = prod.short_desc || '';
      $('#prodDesc').value = prod.description || '';
    } else {
      $('#adminProdModalTitle').textContent = 'បន្ថែមផលិតផលថ្មី (Add Product)';
      $('#prodEditId').value = '';
      $('#adminProductForm').reset();
      $('#prodIcon').value = '🔐';
      $('#prodWarranty').value = '30 Days';
    }
    $('#adminProductModal').classList.remove('hidden');
  }

  // ==================== NAVIGATION ====================
  function switchView(name) {
    haptic('light');
    $$('.view').forEach((v) => v.classList.remove('active'));
    $$('.nav-item').forEach((n) => n.classList.remove('active'));
    $(`#view-${name}`).classList.add('active');
    const navBtn = $(`.nav-item[data-view="${name}"]`);
    if (navBtn) navBtn.classList.add('active');

    if (name === 'orders') loadMyOrders();
    if (name === 'wallet') {
      renderWalletSummary();
      loadMyTopups();
    }
    if (name === 'admin') loadAdminDashboard(false);
  }

  // ==================== EVENT BINDINGS ====================
  function bindEvents() {
    $$('.nav-item').forEach((btn) => {
      btn.addEventListener('click', () => switchView(btn.dataset.view));
    });

    $('#headerBalanceBtn').addEventListener('click', () => switchView('wallet'));

    $('#langToggle').addEventListener('click', () => {
      state.lang = state.lang === 'km' ? 'en' : 'km';
      localStorage.setItem('store_lang', state.lang);
      haptic('light');
      applyI18n();
    });

    $('#searchInput').addEventListener('input', (e) => {
      state.searchQuery = e.target.value;
      $('#clearSearchBtn').classList.toggle('hidden', !state.searchQuery);
      renderProducts();
    });

    $('#clearSearchBtn').addEventListener('click', () => {
      state.searchQuery = '';
      $('#searchInput').value = '';
      $('#clearSearchBtn').classList.add('hidden');
      renderProducts();
    });

    $('#refreshOrdersBtn').addEventListener('click', () => loadMyOrders());
    $('#refreshAdminBtn').addEventListener('click', () => loadAdminDashboard(false));

    // Amount chips
    $$('.chip-amt').forEach((btn) => {
      btn.addEventListener('click', () => {
        $$('.chip-amt').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        $('#topupAmount').value = btn.dataset.amt;
        haptic('light');
      });
    });

    // Receipt upload
    $('#receiptFile').addEventListener('change', async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      $('#receiptLabel').textContent = '⏳ Uploading...';
      const fd = new FormData();
      fd.append('file', file);
      try {
        const headers = {};
        if (tg && tg.initData) headers['X-Telegram-Init-Data'] = tg.initData;
        const res = await fetch('/api/uploads/receipt', { method: 'POST', headers, body: fd });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Upload failed');
        state.uploadedReceiptUrl = data.url;
        $('#receiptLabel').textContent = `✅ ${file.name}`;
        haptic('success');
      } catch (err) {
        $('#receiptLabel').textContent = '📷 ចុចដើម្បីជ្រើសរើសរូបភាពវិក្កយបត្រ';
        showToast(err.message);
      }
    });

    // Submit topup
    $('#submitTopupBtn').addEventListener('click', async () => {
      const amount = Number($('#topupAmount').value);
      const ref = $('#topupRef').value.trim();
      if (!amount || amount <= 0) return showToast('Enter a valid amount');
      if (!ref) return showToast('Please enter Transaction Ref / ID');

      const btn = $('#submitTopupBtn');
      btn.disabled = true;
      try {
        await api('/api/topups', {
          method: 'POST',
          body: JSON.stringify({
            amount,
            method: state.selectedMethodId,
            reference_no: ref,
            receipt_url: state.uploadedReceiptUrl,
          }),
        });
        haptic('success');
        showToast('✅ Top-up submitted! Waiting for admin approval.');
        $('#topupRef').value = '';
        state.uploadedReceiptUrl = '';
        $('#receiptLabel').textContent = '📷 ចុចដើម្បីជ្រើសរើសរូបភាពវិក្កយបត្រ';
        await loadMyTopups();
        if (state.user && state.user.is_admin) loadAdminDashboard(true);
      } catch (err) {
        haptic('error');
        showToast(err.message);
      } finally {
        btn.disabled = false;
      }
    });

    // Admin subtabs
    $$('.subtab').forEach((btn) => {
      btn.addEventListener('click', () => {
        $$('.subtab').forEach((b) => b.classList.remove('active'));
        $$('.admin-sub').forEach((s) => s.classList.remove('active'));
        btn.classList.add('active');
        $(`#admin-sub-${btn.dataset.subtab}`).classList.add('active');
      });
    });

    $('#stockProductSelect').addEventListener('change', (e) => {
      loadAdminStockItems(Number(e.target.value));
    });

    $('#submitBulkStockBtn').addEventListener('click', async () => {
      const product_id = Number($('#stockProductSelect').value);
      const lines = $('#stockBulkLines').value.trim();
      const default_note = $('#stockDefaultNote').value.trim();
      if (!product_id || !lines) return showToast('Select product and paste account lines');
      try {
        const res = await api('/api/admin/stock/bulk', {
          method: 'POST',
          body: JSON.stringify({ product_id, lines, default_note }),
        });
        haptic('success');
        showToast(`✅ Added ${res.added} accounts to stock`);
        $('#stockBulkLines').value = '';
        await loadAdminStockItems(product_id);
        await loadAdminDashboard(false);
        await loadBootstrap();
      } catch (err) {
        showToast(err.message);
      }
    });

    $('#openNewProductBtn').addEventListener('click', () => openAdminProductModal(null));
    $('#closeAdminProdModal').addEventListener('click', () => $('#adminProductModal').classList.add('hidden'));

    $('#adminProductForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const editId = $('#prodEditId').value;
      const payload = {
        category_id: Number($('#prodCategory').value),
        name: $('#prodName').value.trim(),
        icon: $('#prodIcon').value.trim() || '🔐',
        badge: $('#prodBadge').value.trim(),
        price: Number($('#prodPrice').value),
        old_price: Number($('#prodOldPrice').value || 0),
        warranty: $('#prodWarranty').value.trim() || '30 Days',
        short_desc: $('#prodShortDesc').value.trim(),
        description: $('#prodDesc').value.trim(),
        is_active: 1,
      };
      try {
        if (editId) {
          await api(`/api/admin/products/${editId}`, { method: 'PUT', body: JSON.stringify(payload) });
          showToast('✅ Product updated');
        } else {
          await api('/api/admin/products', { method: 'POST', body: JSON.stringify(payload) });
          showToast('✅ Product created');
        }
        $('#adminProductModal').classList.add('hidden');
        await loadAdminDashboard(false);
        await loadBootstrap();
      } catch (err) {
        showToast(err.message);
      }
    });

    // Backdrop click to close modals
    ['#productModal', '#orderSuccessModal', '#adminProductModal'].forEach((id) => {
      $(id).addEventListener('click', (e) => {
        if (e.target === $(id)) $(id).classList.add('hidden');
      });
    });
  }

  // ==================== INIT ====================
  async function init() {
    bindEvents();
    applyI18n();
    try {
      await loadBootstrap();
    } catch (err) {
      showToast(err.message, 5000);
    }
  }

  init();
})();
