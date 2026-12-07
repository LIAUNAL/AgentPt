const slides = Array.from(document.querySelectorAll(".slide"));
const railModules = Array.from(document.querySelectorAll(".rail-module"));
const railTitles = Array.from(document.querySelectorAll(".rail-title"));
const counter = document.getElementById("counter");
const prevBtn = document.getElementById("prev");
const nextBtn = document.getElementById("next");
const deckApp = document.querySelector(".deck-app");
const statusRegion = document.getElementById("slide-status");
const STORAGE_KEY = "deck-slide-v2";

let current = 0;
let cleanupTimer = null;
let lastModule = null;
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

const modeMap = {
  0: "normal",
  1: "command",
  2: "insert",
  3: "visual",
  4: "replace",
  5: "terminal",
  6: "normal",
  7: "command",
  8: "insert",
  9: "visual",
  10: "replace",
  11: "terminal"
};

function buildDots() {
  const moduleMap = {};
  slides.forEach((slide, idx) => {
    const mod = slide.dataset.module;
    if (!moduleMap[mod]) moduleMap[mod] = [];
    moduleMap[mod].push(idx);
  });

  Object.entries(moduleMap).forEach(([mod, indices]) => {
    const container = document.getElementById(`dots-${mod}`);
    if (!container) return;
    indices.forEach((slideIdx) => {
      const pip = document.createElement("button");
      pip.className = "rail-pip";
      pip.dataset.slide = slideIdx;
      pip.setAttribute("aria-label", `Diapositiva ${slideIdx + 1}`);
      pip.addEventListener("click", () => render(slideIdx));
      container.appendChild(pip);
    });
  });
}

// El almacenamiento puede estar bloqueado (modo privado, cookies de
// terceros en un iframe): el deck debe arrancar igual, sin recordar posición.
function savedPosition() {
  try {
    const saved = Number(localStorage.getItem(STORAGE_KEY));
    return Number.isInteger(saved) && saved > 0 ? saved : 0;
  } catch (_) {
    return 0;
  }
}

function savePosition() {
  try {
    localStorage.setItem(STORAGE_KEY, current);
  } catch (_) {}
}

// «#12» en la dirección abre la diapositiva 12: el mismo número que
// muestran el contador y el rótulo de cada lámina.
function slideFromHash() {
  const match = /^#(\d+)$/.exec(window.location.hash);
  if (!match) return null;
  const number = Number(match[1]);
  return number >= 1 && number <= slides.length ? number - 1 : null;
}

// replaceState no añade entradas al historial: «atrás» sigue saliendo del
// deck en vez de recorrer las diapositivas vistas.
function updateHash() {
  try {
    history.replaceState(null, "", `#${current + 1}`);
  } catch (_) {}
}

function pad(value) {
  return String(value).padStart(2, "0");
}

function cleanupTransitionClasses(slide) {
  slide.classList.remove(
    "is-entering",
    "is-leaving",
    "from-next",
    "from-prev",
    "to-next",
    "to-prev"
  );
}

// El cambio de diapositiva es solo visual: sin este aviso, un lector de
// pantalla no se entera de que el contenido es otro.
function announceSlide() {
  if (!statusRegion) return;
  const heading = slides[current].querySelector("h1, h2");
  const title = heading ? heading.textContent.replace(/\s+/g, " ").trim() : "";
  statusRegion.textContent = `Diapositiva ${current + 1} de ${slides.length}${title ? `: ${title}` : ""}`;
}

function updateChrome() {
  const pips = Array.from(document.querySelectorAll(".rail-pip"));
  pips.forEach((pip) => {
    const isCurrent = Number(pip.dataset.slide) === current;
    pip.classList.toggle("is-active", isCurrent);
    if (isCurrent) pip.setAttribute("aria-current", "true");
    else pip.removeAttribute("aria-current");
  });

  const currentModule = slides[current]?.dataset.module;
  const moduleChanged = currentModule !== lastModule;
  railModules.forEach((mod) => {
    const isActive = mod.dataset.module === currentModule;
    mod.classList.toggle("is-active-module", isActive);
    if (isActive && moduleChanged) {
      mod.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
    }
  });
  lastModule = currentModule;

  counter.textContent = `${pad(current + 1)} / ${pad(slides.length)}`;

  prevBtn.disabled = current === 0;
  nextBtn.disabled = current === slides.length - 1;

  const tone = slides[current]?.dataset.tone;
  const moduleIdx = Number(currentModule);
  const mode = modeMap[moduleIdx] || "normal";

  deckApp.className = deckApp.className
    .replace(/tone-\w+/g, "")
    .replace(/mode-\w+/g, "")
    .replace(/\s+/g, " ")
    .trim();

  if (tone) deckApp.classList.add(`tone-${tone}`);
  deckApp.classList.add(`mode-${mode}`);
}

function render(index, options = {}) {
  const { animate = true, announce = true } = options;
  const next = Math.max(0, Math.min(index, slides.length - 1));

  if (next === current) {
    updateChrome();
    return;
  }

  const previous = current;
  current = next;
  savePosition();
  updateHash();
  if (announce) announceSlide();

  // Una pulsacion nueva cancela la transicion en curso en vez de descartarse.
  if (cleanupTimer) {
    window.clearTimeout(cleanupTimer);
    cleanupTimer = null;
  }

  const currentSlide = slides[current];
  const previousSlide = slides[previous];

  // Lo que esté sonando en la diapositiva que se deja no sigue oculto.
  previousSlide.querySelectorAll("video, audio").forEach((media) => media.pause());

  // El video no se descarga al abrir el deck: sus metadatos (la duración)
  // se piden al llegar a su diapositiva.
  currentSlide.querySelectorAll('video[preload="none"]').forEach((video) => {
    video.preload = "metadata";
  });

  // Cualquier slide ajeno a la transicion vuelve a su estado de reposo.
  slides.forEach((slide, idx) => {
    if (idx !== current && idx !== previous) {
      cleanupTransitionClasses(slide);
      slide.classList.remove("is-active");
    }
  });

  cleanupTransitionClasses(previousSlide);
  cleanupTransitionClasses(currentSlide);

  if (!animate || reduceMotion.matches) {
    previousSlide.classList.remove("is-active");
    currentSlide.classList.add("is-active");
    updateChrome();
    return;
  }

  const direction = next > previous ? "next" : "prev";

  previousSlide.classList.remove("is-active");
  previousSlide.classList.add("is-leaving", direction === "next" ? "to-next" : "to-prev");

  currentSlide.classList.add("is-active", "is-entering", direction === "next" ? "from-next" : "from-prev");

  cleanupTimer = window.setTimeout(() => {
    slides.forEach((slide) => {
      cleanupTransitionClasses(slide);
      if (slide !== slides[current]) slide.classList.remove("is-active");
    });
    cleanupTimer = null;
  }, 440);

  updateChrome();
}

railTitles.forEach((title) => {
  title.addEventListener("click", () => {
    const firstSlide = Number(title.dataset.first);
    if (!Number.isFinite(firstSlide)) return;
    render(firstSlide);
  });
});

prevBtn.addEventListener("click", () => render(current - 1));
nextBtn.addEventListener("click", () => render(current + 1));

// Elementos que ya usan esas teclas y gestos para lo suyo: el reproductor
// busca con las flechas y pausa con Espacio; un campo de texto las escribe.
const OWN_INPUT = "video, audio, input, textarea, select, [contenteditable]";

function hasKeyboardFocus(element) {
  try {
    return element.matches(":focus-visible");
  } catch (_) {
    return true;
  }
}

window.addEventListener("keydown", (event) => {
  // Con Ctrl, Alt o Meta la tecla es un atajo del navegador (Alt+← vuelve
  // atrás, Ctrl+F busca): no es una orden para el deck.
  if (event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey) return;

  const target = event.target instanceof Element ? event.target : null;
  if (target && target.closest(OWN_INPUT)) return;

  const opts = { animate: !event.repeat };

  if (event.key === " ") {
    // Espacio activa el control al que se llegó con el teclado; en cualquier
    // otro caso avanza, y con Mayús retrocede.
    if (target && target.closest("button, a[href], summary") && hasKeyboardFocus(target)) return;
    event.preventDefault();
    render(current + (event.shiftKey ? -1 : 1), opts);
    return;
  }

  if (event.key === "f" || event.key === "F") {
    if (!event.repeat) document.body.classList.toggle("focus-mode");
    return;
  }

  if (event.shiftKey) return;

  switch (event.key) {
    case "ArrowRight":
    case "PageDown":
      event.preventDefault();
      render(current + 1, opts);
      break;
    case "ArrowLeft":
    case "PageUp":
      event.preventDefault();
      render(current - 1, opts);
      break;
    case "Home":
      event.preventDefault();
      render(0);
      break;
    case "End":
      event.preventDefault();
      render(slides.length - 1);
      break;
  }
});

// Un gesto cambia de diapositiva solo si es claramente horizontal y no
// empezó sobre algo que ya se desliza de lado, como la barra de módulos.
function scrollsSideways(element) {
  for (let node = element; node && node !== document.body; node = node.parentElement) {
    if (node.scrollWidth > node.clientWidth + 1) {
      const overflowX = getComputedStyle(node).overflowX;
      if (overflowX === "auto" || overflowX === "scroll") return true;
    }
  }
  return false;
}

let touchStart = null;

window.addEventListener("touchstart", (event) => {
  const target = event.target instanceof Element ? event.target : null;
  if (event.touches.length !== 1 || !target || target.closest(OWN_INPUT) || scrollsSideways(target)) {
    touchStart = null;
    return;
  }
  const touch = event.changedTouches[0];
  touchStart = { x: touch.clientX, y: touch.clientY };
}, { passive: true });

window.addEventListener("touchend", (event) => {
  if (!touchStart) return;
  const touch = event.changedTouches[0];
  const dx = touch.clientX - touchStart.x;
  const dy = touch.clientY - touchStart.y;
  touchStart = null;
  if (Math.abs(dx) < 40 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
  render(current + (dx < 0 ? 1 : -1));
}, { passive: true });

window.addEventListener("touchcancel", () => {
  touchStart = null;
}, { passive: true });

window.addEventListener("hashchange", () => {
  const linked = slideFromHash();
  if (linked !== null) render(linked);
});

buildDots();
const initial = slideFromHash();
render(initial !== null ? initial : savedPosition(), { animate: false, announce: false });
