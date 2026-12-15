(() => {
  "use strict";

  const BASE = window.location.pathname.includes("/web/") ? ".." : ".";
  const GITHUB_REPO = "https://github.com/Smizmaul-ti/TechLibrary";
  const GITHUB_BLOB = `${GITHUB_REPO}/blob/main`;

  const CATEGORY_ICONS = {
    "Engenharia e Arquitetura de Software": "icon-cat-engenharia.svg",
    "Algoritmos e Fundamentos": "icon-cat-algoritmos.svg",
    "Web, Mobile e APIs": "icon-cat-web.svg",
    "DevOps e Cloud": "icon-cat-devops.svg",
    "Dados, BI e Estatística": "icon-cat-dados.svg",
    "Agilidade e Qualidade": "icon-cat-agilidade.svg",
    "Carreira, Produto e Soft Skills": "icon-cat-carreira.svg",
    "Liderança e Cultura": "icon-cat-lideranca.svg",
  };

  const LANGUAGES = {
    "pt-BR": "Português",
    en: "Inglês",
  };

  const ROLES = {
    editor: "Organização",
    translator: "Tradução",
  };

  const state = {
    books: [],
    categories: [],
    query: "",
    category: "all",
    language: "all",
  };

  const els = {
    banner: document.getElementById("header-banner"),
    themeToggle: document.getElementById("theme-toggle"),
    metricBooks: document.getElementById("metric-books"),
    metricCats: document.getElementById("metric-cats"),
    searchInput: document.getElementById("search-input"),
    clearSearch: document.getElementById("clear-search"),
    categoryFilter: document.getElementById("category-filter"),
    langButtons: Array.from(document.querySelectorAll(".lang-btn")),
    clearAll: document.getElementById("clear-all"),
    categoryNav: document.getElementById("category-nav"),
    categoryNavList: document.getElementById("category-nav-list"),
    resultsCounter: document.getElementById("results-counter"),
    statusBox: document.getElementById("catalog-status"),
    catalogRoot: document.getElementById("catalog-root"),
  };

  function normalizeText(value) {
    return (value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function slugify(value) {
    return value
      .trim()
      .toLowerCase()
      .replace(/[^\w\- ]/g, "")
      .replace(/ /g, "-");
  }

  function applyTheme(theme, persist) {
    const isDark = theme === "dark";
    document.documentElement.setAttribute("data-theme", theme);
    if (els.banner) {
      els.banner.src = `${BASE}/assets/branding/techlibrary-header-${isDark ? "dark" : "light"}.svg`;
    }
    if (els.themeToggle) {
      els.themeToggle.textContent = isDark ? "☀️" : "🌙";
      els.themeToggle.setAttribute("data-icon", isDark ? "sun" : "moon");
      const label = isDark ? "Alternar para tema claro" : "Alternar para tema escuro";
      els.themeToggle.setAttribute("title", label);
      els.themeToggle.setAttribute("aria-label", label);
    }
    if (persist) {
      try {
        localStorage.setItem("tl-theme", theme);
      } catch (e) {
        // fallback silencioso se localStorage estiver bloqueado
      }
    }
  }

  function initTheme() {
    const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    applyTheme(current, false);

    if (els.themeToggle) {
      els.themeToggle.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        applyTheme(next, true);
      });
    }

    if (window.matchMedia) {
      const mq = window.matchMedia("(prefers-color-scheme: dark)");
      mq.addEventListener("change", (ev) => {
        try {
          if (localStorage.getItem("tl-theme")) return;
        } catch (e) {
          // segue preferência do sistema
        }
        applyTheme(ev.matches ? "dark" : "light", false);
      });
    }
  }

  function buildBookElement(book, index) {
    const pdfHref = `${GITHUB_BLOB}/${book.files.pdf.split("/").map(encodeURIComponent).join("/")}`;
    const coverSrc = `${BASE}/${book.files.cover}`;

    const article = document.createElement("article");
    article.className = "book-item";

    const coverLink = document.createElement("a");
    coverLink.className = "book-cover-link";
    coverLink.href = pdfHref;
    coverLink.target = "_blank";
    coverLink.rel = "noopener noreferrer";

    const img = document.createElement("img");
    img.className = "book-cover";
    img.src = coverSrc;
    img.alt = `Capa de ${book.title}`;
    img.width = 82;
    if (book.audit && book.audit.coverOptimization) {
      img.height = Math.round((82 * book.audit.coverOptimization.heightPixels) / book.audit.coverOptimization.widthPixels);
    } else {
      img.height = 115;
    }
    if (index > 5) {
      img.loading = "lazy";
    }
    img.decoding = "async";
    coverLink.appendChild(img);
    article.appendChild(coverLink);

    const body = document.createElement("div");
    body.className = "book-body";

    const titleEl = document.createElement("h5");
    titleEl.className = "book-title";
    const titleLink = document.createElement("a");
    titleLink.href = pdfHref;
    titleLink.target = "_blank";
    titleLink.rel = "noopener noreferrer";
    titleLink.textContent = book.title;
    titleEl.appendChild(titleLink);
    body.appendChild(titleEl);

    const creditsEl = document.createElement("p");
    creditsEl.className = "book-credits";
    const authors = book.authors || [];
    const contributors = book.contributors || [];
    if (authors.length > 0) {
      const strongAuthor = document.createElement("strong");
      strongAuthor.textContent = "Autor:";
      creditsEl.appendChild(strongAuthor);
      creditsEl.appendChild(document.createTextNode(` ${authors[0]}`));
      if (authors.length > 1) {
        creditsEl.appendChild(document.createElement("br"));
        const strongCo = document.createElement("strong");
        strongCo.textContent = "Coautores:";
        creditsEl.appendChild(strongCo);
        creditsEl.appendChild(document.createTextNode(` ${authors.slice(1).join(", ")}`));
      }
    }
    contributors.forEach((c, idx) => {
      if (authors.length > 0 || idx > 0) {
        creditsEl.appendChild(document.createElement("br"));
      }
      const strongRole = document.createElement("strong");
      strongRole.textContent = `${ROLES[c.role] || c.role}:`;
      creditsEl.appendChild(strongRole);
      creditsEl.appendChild(document.createTextNode(` ${c.name}`));
    });
    if (authors.length === 0 && contributors.length === 0) {
      const strongNone = document.createElement("strong");
      strongNone.textContent = "Autoria:";
      creditsEl.appendChild(strongNone);
      creditsEl.appendChild(document.createTextNode(" não identificada"));
    }
    body.appendChild(creditsEl);

    const descEl = document.createElement("p");
    descEl.className = "book-desc";
    descEl.textContent = book.description || "";
    body.appendChild(descEl);

    if ((book.description && book.description.length > 95) || book.title.length > 52) {
      const expandBtn = document.createElement("button");
      expandBtn.type = "button";
      expandBtn.className = "book-expand-btn";
      expandBtn.setAttribute("aria-expanded", "false");
      expandBtn.textContent = "Ver texto completo";
      expandBtn.addEventListener("click", () => {
        const expanded = article.classList.toggle("is-expanded");
        expandBtn.setAttribute("aria-expanded", String(expanded));
        expandBtn.textContent = expanded ? "Recolher" : "Ver texto completo";
      });
      body.appendChild(expandBtn);
    }

    const metaEl = document.createElement("p");
    metaEl.className = "book-meta";
    const strongLang = document.createElement("strong");
    strongLang.textContent = "Idioma:";
    metaEl.appendChild(strongLang);
    metaEl.appendChild(document.createTextNode(` ${LANGUAGES[book.language] || book.language} · `));

    const readLink = document.createElement("a");
    readLink.href = pdfHref;
    readLink.target = "_blank";
    readLink.rel = "noopener noreferrer";
    readLink.textContent = "Ler online";
    metaEl.appendChild(readLink);

    if (book.official_url) {
      metaEl.appendChild(document.createTextNode(" · "));
      const offLink = document.createElement("a");
      offLink.href = book.official_url;
      offLink.target = "_blank";
      offLink.rel = "noopener noreferrer";
      offLink.textContent = "Edição oficial";
      metaEl.appendChild(offLink);
    }
    body.appendChild(metaEl);

    article.appendChild(body);
    return article;
  }

  function populateCategoryControls() {
    state.categories.forEach((cat) => {
      const opt = document.createElement("option");
      opt.value = cat;
      opt.textContent = cat;
      els.categoryFilter.appendChild(opt);

      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = `#${slugify(cat)}`;
      a.textContent = cat;
      a.addEventListener("click", () => {
        if (state.category !== "all" && state.category !== cat) {
          state.category = "all";
          els.categoryFilter.value = "all";
          renderCatalog();
        }
        els.categoryNav.open = false;
      });
      li.appendChild(a);
      els.categoryNavList.appendChild(li);
    });
  }

  function matchesFilters(book) {
    if (state.category !== "all" && book.category !== state.category) {
      return false;
    }
    if (state.language !== "all" && book.language !== state.language) {
      return false;
    }
    if (state.query) {
      return book._searchIndex.includes(state.query);
    }
    return true;
  }

  function clearAllFilters() {
    state.query = "";
    state.category = "all";
    state.language = "all";
    els.searchInput.value = "";
    els.categoryFilter.value = "all";
    els.langButtons.forEach((btn) => {
      const active = btn.dataset.lang === "all";
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
    renderCatalog();
  }

  function renderCatalog() {
    const filtered = state.books.filter(matchesFilters);
    const hasActiveFilter = Boolean(state.query) || state.category !== "all" || state.language !== "all";

    els.clearSearch.hidden = !els.searchInput.value;
    els.clearAll.hidden = !hasActiveFilter;

    if (hasActiveFilter) {
      els.resultsCounter.hidden = false;
      els.resultsCounter.textContent = `Exibindo ${filtered.length} de ${state.books.length} livros`;
    } else {
      els.resultsCounter.hidden = true;
      els.resultsCounter.textContent = "";
    }

    els.catalogRoot.textContent = "";

    if (filtered.length === 0) {
      els.statusBox.hidden = false;
      els.statusBox.textContent = "";
      const p = document.createElement("p");
      p.textContent = "Nenhum livro encontrado para os filtros aplicados.";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "clear-all-btn";
      btn.textContent = "Limpar filtros";
      btn.addEventListener("click", clearAllFilters);
      els.statusBox.appendChild(p);
      els.statusBox.appendChild(btn);
      return;
    }

    els.statusBox.hidden = true;

    const byCat = new Map();
    state.categories.forEach((c) => byCat.set(c, []));
    filtered.forEach((book) => {
      if (!byCat.has(book.category)) byCat.set(book.category, []);
      byCat.get(book.category).push(book);
    });

    let globalIndex = 0;
    state.categories.forEach((cat) => {
      const items = byCat.get(cat) || [];
      if (items.length === 0) return;

      const section = document.createElement("section");
      section.className = "category-section";
      section.id = slugify(cat);

      const heading = document.createElement("h4");
      heading.className = "category-heading";
      const iconFile = CATEGORY_ICONS[cat];
      if (iconFile) {
        const iconImg = document.createElement("img");
        iconImg.src = `${BASE}/assets/branding/${iconFile}`;
        iconImg.width = 17;
        iconImg.height = 17;
        iconImg.alt = "";
        heading.appendChild(iconImg);
      }
      heading.appendChild(document.createTextNode(cat));
      section.appendChild(heading);

      const hr = document.createElement("hr");
      hr.className = "category-divider";
      section.appendChild(hr);

      const list = document.createElement("div");
      list.className = "book-list";
      items.forEach((book) => {
        list.appendChild(buildBookElement(book, globalIndex));
        globalIndex += 1;
      });
      section.appendChild(list);

      els.catalogRoot.appendChild(section);
    });
  }

  function bindEvents() {
    els.searchInput.addEventListener("input", () => {
      state.query = normalizeText(els.searchInput.value);
      renderCatalog();
    });

    els.clearSearch.addEventListener("click", () => {
      state.query = "";
      els.searchInput.value = "";
      els.searchInput.focus();
      renderCatalog();
    });

    els.categoryFilter.addEventListener("change", () => {
      state.category = els.categoryFilter.value;
      renderCatalog();
    });

    els.langButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.language = btn.dataset.lang || "all";
        els.langButtons.forEach((b) => {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", String(active));
        });
        renderCatalog();
      });
    });

    els.clearAll.addEventListener("click", clearAllFilters);
  }

  async function init() {
    initTheme();
    bindEvents();

    try {
      const resp = await fetch(`${BASE}/catalog/books.json`);
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const data = await resp.json();
      const publicBooks = (data.books || []).filter((b) => b.files && b.files.pdf);

      const orderList = data.category_order || [];
      const orderIdx = new Map(orderList.map((name, i) => [name, i]));
      const catSet = Array.from(new Set(publicBooks.map((b) => b.category)));
      catSet.sort((a, b) => {
        const ia = orderIdx.has(a) ? orderIdx.get(a) : orderList.length;
        const ib = orderIdx.has(b) ? orderIdx.get(b) : orderList.length;
        return ia !== ib ? ia - ib : a.localeCompare(b, "pt-BR");
      });

      publicBooks.sort((a, b) => {
        const da = typeof a.display_order === "number" ? a.display_order : 999999;
        const db = typeof b.display_order === "number" ? b.display_order : 999999;
        return da !== db ? da - db : a.title.localeCompare(b.title, "pt-BR");
      });

      publicBooks.forEach((book) => {
        const people = [
          ...(book.authors || []),
          ...((book.contributors || []).map((c) => c.name)),
        ];
        book._searchIndex = normalizeText(`${book.title} ${people.join(" ")}`);
      });

      state.books = publicBooks;
      state.categories = catSet;

      if (els.metricBooks) els.metricBooks.textContent = String(publicBooks.length);
      if (els.metricCats) els.metricCats.textContent = String(catSet.length);

      populateCategoryControls();
      renderCatalog();
    } catch (err) {
      els.statusBox.hidden = false;
      els.statusBox.textContent = "Não foi possível carregar o catálogo no momento. Tente recarregar a página.";
    }
  }

  init();
})();
