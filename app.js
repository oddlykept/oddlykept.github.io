(() => {
  const searchInput = document.getElementById('archive-search');
  const resetBtn = document.getElementById('reset-filters');
  const statusEl = document.getElementById('filter-status');
  const pillarButtons = Array.from(document.querySelectorAll('.filter-btn'));
  const bracketButtons = Array.from(document.querySelectorAll('.bracket-btn'));
  const cards = Array.from(document.querySelectorAll('.card'));
  const pillarSections = Array.from(document.querySelectorAll('.pillar-section'));
  const anchorButtons = Array.from(document.querySelectorAll('.btn-anchor'));

  let activePillar = 'all';
  let activeBracket = 'all';
  let searchQuery = '';

  function updateFilters() {
    const query = searchQuery.trim().toLowerCase();
    let visibleCount = 0;

    cards.forEach((card) => {
      const cardPillar = card.dataset.pillar;
      const cardBracket = Number(card.dataset.bracket || '0');
      const cardText = card.textContent.toLowerCase();

      const matchesPillar = activePillar === 'all' || cardPillar === activePillar;
      const matchesBracket =
        activeBracket === 'all' || cardBracket <= Number(activeBracket);
      const matchesQuery = !query || cardText.includes(query);

      const isVisible = matchesPillar && matchesBracket && matchesQuery;
      card.hidden = !isVisible;
      if (isVisible) visibleCount += 1;
    });

    pillarSections.forEach((section) => {
      const sectionCards = section.querySelectorAll('.card:not([hidden])');
      section.hidden = sectionCards.length === 0;
    });

    const isFiltered =
      activePillar !== 'all' || activeBracket !== 'all' || query.length > 0;
    resetBtn.hidden = !isFiltered;

    if (visibleCount === 0) {
      statusEl.textContent = 'No objects match the current filter. Clear filters to view all 10.';
    } else if (!isFiltered) {
      statusEl.textContent = `Showing all ${visibleCount} curated objects across 3 pillars.`;
    } else {
      statusEl.textContent = `Showing ${visibleCount} matching ${visibleCount === 1 ? 'object' : 'objects'}.`;
    }
  }

  pillarButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activePillar = btn.dataset.pillar || 'all';
      pillarButtons.forEach((b) =>
        b.setAttribute('aria-pressed', String(b === btn))
      );
      updateFilters();
    });
  });

  bracketButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeBracket = btn.dataset.bracket || 'all';
      bracketButtons.forEach((b) =>
        b.setAttribute('aria-pressed', String(b === btn))
      );
      updateFilters();
    });
  });

  searchInput.addEventListener('input', () => {
    searchQuery = searchInput.value;
    updateFilters();
  });

  resetBtn.addEventListener('click', () => {
    activePillar = 'all';
    activeBracket = 'all';
    searchQuery = '';
    searchInput.value = '';
    pillarButtons.forEach((b) =>
      b.setAttribute('aria-pressed', String(b.dataset.pillar === 'all'))
    );
    bracketButtons.forEach((b) =>
      b.setAttribute('aria-pressed', String(b.dataset.bracket === 'all'))
    );
    updateFilters();
    searchInput.focus();
  });

  anchorButtons.forEach((btn) => {
    btn.addEventListener('click', async () => {
      const anchor = btn.dataset.anchor;
      if (!anchor) return;
      const base = window.location.href.split('#')[0];
      const url = `${base}#${anchor}`;
      const original = btn.textContent;

      try {
        await navigator.clipboard.writeText(url);
        btn.textContent = 'Copied link';
      } catch {
        window.location.hash = anchor;
        btn.textContent = 'Jumped to #' + anchor;
      }

      window.setTimeout(() => {
        btn.textContent = original;
      }, 1500);
    });
  });

  updateFilters();
})();
