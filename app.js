(() => {
  const searchInput = document.getElementById('archive-search');
  const statusEl = document.getElementById('filter-status');
  const filterButtons = Array.from(document.querySelectorAll('.filter-chip'));
  const indexRows = Array.from(document.querySelectorAll('#cabinet-index > li'));
  const anchorButtons = Array.from(document.querySelectorAll('.anchor-copy'));

  let activeFilter = 'all';
  let query = '';

  function applyCabinetFilter() {
    const q = query.trim().toLowerCase();
    let visible = 0;

    indexRows.forEach((row) => {
      const pillar = row.dataset.pillar || '';
      const maxPrice = Number(row.dataset.max || '0');
      const kw = (row.dataset.kw || '').toLowerCase();
      const text = `${row.textContent} ${kw}`.toLowerCase();

      let matchesChip = true;
      if (activeFilter === 'under-1500') {
        matchesChip = maxPrice <= 1500;
      } else if (activeFilter !== 'all') {
        matchesChip = pillar === activeFilter;
      }

      const matchesQuery = !q || text.includes(q);
      const show = matchesChip && matchesQuery;
      row.hidden = !show;
      if (show) visible += 1;
    });

    if (visible === 0) {
      statusEl.textContent = 'No objects match your search. Clear the filter to view all 15 entries.';
    } else if (activeFilter === 'all' && !q) {
      statusEl.textContent = `Showing all ${visible} objects in the Week 1 cabinet.`;
    } else {
      statusEl.textContent = `Showing ${visible} matching ${visible === 1 ? 'object' : 'objects'}.`;
    }
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeFilter = btn.dataset.filter || 'all';
      filterButtons.forEach((b) =>
        b.setAttribute('aria-pressed', String(b === btn))
      );
      applyCabinetFilter();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', () => {
      query = searchInput.value;
      applyCabinetFilter();
    });
  }

  anchorButtons.forEach((btn) => {
    btn.addEventListener('click', async () => {
      const anchor = btn.dataset.anchor;
      if (!anchor) return;
      const base = window.location.href.split('#')[0];
      const url = `${base}#${anchor}`;
      const original = btn.textContent;
      try {
        await navigator.clipboard.writeText(url);
        btn.textContent = 'Copied';
      } catch {
        window.location.hash = anchor;
        btn.textContent = '#' + anchor;
      }
      window.setTimeout(() => {
        btn.textContent = original;
      }, 1400);
    });
  });

  // Ensure initial peek row is marked cleanly if system.js hasn't already
  const firstPeek = document.querySelector('[data-peek-to]');
  if (firstPeek && !document.querySelector('[data-peek-to].is-on')) {
    firstPeek.classList.add('is-on');
  }
})();
