async function api(url, options = {}) {
  const csrf = document.cookie.split('; ').find(x => x.startsWith('csrftoken='))?.split('=')[1];
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (csrf) headers['X-CSRFToken'] = csrf;
  const res = await fetch(url, { credentials: 'same-origin', ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || data.detail || 'Request failed');
  return data;
}

function money(value, mode) {
  const formatted = '₹' + Number(value).toLocaleString('en-IN');
  return mode === 'Rent' ? `${formatted}<small>/month</small>` : formatted;
}

function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  }[c]));
}

function propertyCard(p) {
  const soldBadge = p.status === 'Sold' ? `<span class="badge badge-sold">Sold</span>` : '';
  const rentClass = p.listing_type === 'Rent' ? 'badge-rent' : '';
  const heart = p.is_wishlisted ? '♥' : '♡';
  const savedClass = p.is_wishlisted ? 'saved' : '';

  return `
    <article class="property-card">
      <div class="property-img" style="background-image:url('${escapeHtml(p.image_url || '')}')">
        <div class="badge-group">
          <span class="badge ${rentClass}">For ${escapeHtml(p.listing_type)}</span>
          ${soldBadge}
        </div>
        <button type="button" class="wishlist-icon-btn ${savedClass}" data-wishlist="${p.id}" title="Save to Wishlist">${heart}</button>
      </div>
      <div class="property-body">
        <span class="prop-type-tag">${escapeHtml(p.property_type)}</span>
        <h3>${escapeHtml(p.title)}</h3>
        <div class="price">${money(p.price, p.listing_type)}</div>
        <p class="location-line">📍 ${escapeHtml(p.city)}, ${escapeHtml(p.state)}</p>
        <div class="meta">
          <span>${p.bedrooms || 0} BHK</span>
          <span>·</span>
          <span>${p.bathrooms || 0} Bathrooms</span>
          <span>·</span>
          <span>${Number(p.area_sqft).toLocaleString('en-IN')} sq. ft.</span>
        </div>
        <div class="card-actions">
          <a class="small-btn" href="/properties/${p.id}/">View Details →</a>
        </div>
      </div>
    </article>
  `;
}

function bindWishlistButtons(root = document) {
  root.querySelectorAll('[data-wishlist]').forEach(btn => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', async e => {
      e.preventDefault();
      try {
        const res = await api('/api/wishlist/toggle/', {
          method: 'POST',
          body: JSON.stringify({ property_id: btn.dataset.wishlist })
        });
        if (btn.classList.contains('wishlist-icon-btn')) {
          btn.textContent = res.saved ? '♥' : '♡';
          btn.classList.toggle('saved', res.saved);
        } else {
          btn.textContent = res.saved ? '♥ Saved in Wishlist' : '♡ Save to Wishlist';
        }
      } catch (err) {
        alert(err.message);
      }
    });
  });
}

function initThemeToggle() {
  const toggleBtn = document.getElementById('themeToggle');
  const savedTheme = localStorage.getItem('myhomehub_theme');
  if (savedTheme === 'dark') {
    document.documentElement.classList.add('dark-mode');
    document.body.classList.add('dark-mode');
  }
  function updateButtonLabel() {
    if (!toggleBtn) return;
    const isDark = document.body.classList.contains('dark-mode') || document.documentElement.classList.contains('dark-mode');
    toggleBtn.textContent = isDark ? '☀️ Light' : '🌙 Dark';
  }
  updateButtonLabel();

  toggleBtn?.addEventListener('click', () => {
    document.documentElement.classList.toggle('dark-mode');
    const isDark = document.body.classList.toggle('dark-mode');
    localStorage.setItem('myhomehub_theme', isDark ? 'dark' : 'light');
    updateButtonLabel();
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  bindWishlistButtons();

  const grid = document.querySelector('#propertyGrid');
  if (grid) {
    const form = document.querySelector('#filterForm');
    async function load() {
      const params = new URLSearchParams(new FormData(form));
      const data = await api('/api/properties/?' + params.toString());
      grid.innerHTML = data.results.map(propertyCard).join('') || '<p>No properties found.</p>';
      bindWishlistButtons(grid);
      const count = document.querySelector('#resultCount');
      if (count) count.textContent = data.count + ' properties found';
    }
    form?.addEventListener('change', load);
    form?.addEventListener('submit', e => {
      e.preventDefault();
      load();
    });
    load().catch(e => {
      grid.innerHTML = '<p>' + escapeHtml(e.message) + '</p>';
    });
  }
});
