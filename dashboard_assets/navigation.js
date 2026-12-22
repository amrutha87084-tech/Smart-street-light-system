const logo = `<svg viewBox="0 0 44 48" aria-hidden="true">
  <path class="logo-beam" d="M24 15h11l6 24H17Z"/>
  <path d="M8 43V23C8 14 14 9 23 9" fill="none" stroke="currentColor"
        stroke-width="4.2" stroke-linecap="round"/>
  <path d="M20 7c6-2 13-2 18 1l2 2-2 3c-5 3-11 3-17 1l-4-3Z" fill="currentColor"/>
  <path class="lip" d="M22 11c4-1 10-1 15-1l-2 2c-4 1-9 1-13-1Z"/>
</svg>`;
const views = ["Monitor", "Analytics", "Reports"];
const icons = `<svg class="sun" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7">
  <circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>
</svg><svg class="moon" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
  <path d="M19.5 15A8 8 0 0 1 9 4.5 8 8 0 1 0 19.5 15Z"/>
</svg>`;

export default function ({parentElement}) {
  if (parentElement.querySelector(".topbar")) return;
  const root = document.documentElement;
  const topbar = document.createElement("header");
  topbar.className = "topbar";
  topbar.innerHTML = `<div class="wordmark">${logo}<span>Streetlight</span></div>
    <nav aria-label="Dashboard sections">
      ${views.map(view => `<button type="button" data-view="${view.toLowerCase()}">${view}</button>`).join("")}
    </nav>
    <button type="button" class="theme">${icons}</button>`;
  parentElement.append(topbar);
  const themeButton = topbar.querySelector(".theme");
  const buttons = [...topbar.querySelectorAll("[data-view]")];

  function navigate(view) {
    root.dataset.streetlightView = view;
    buttons.forEach(button => {
      if (button.dataset.view === view) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    topbar.style.setProperty("--nav-index", buttons.findIndex(button => button.dataset.view === view));
  }

  function applyTheme(theme) {
    root.dataset.streetlightTheme = theme;
    topbar.dataset.theme = theme;
    themeButton.setAttribute("aria-label", `Switch to ${theme === "dark" ? "light" : "dark"} appearance`);
  }

  let savedTheme;
  try { savedTheme = localStorage.getItem("streetlight-theme"); } catch {}
  applyTheme(savedTheme === "dark" ? "dark" : "light");
  navigate(root.dataset.streetlightView || "monitor");
  for (const button of buttons) {
    button.onclick = () => {
      const view = button.dataset.view;
      navigate(view);
      if (matchMedia("(max-width:760px)").matches) {
        const target = view === "monitor" ? "monitor_controls" : `${view}_view`;
        document.querySelector(`.st-key-${target}`)?.scrollIntoView({block: "start", behavior: "instant"});
      }
    };
  }
  themeButton.onclick = () => {
    const theme = root.dataset.streetlightTheme === "dark" ? "light" : "dark";
    applyTheme(theme);
    try { localStorage.setItem("streetlight-theme", theme); } catch {}
  };

  let pendingSeek;
  function seek(time, light) {
    if (!Number.isFinite(time) || time < 0) return;
    const player = document.querySelector(".st-key-run_video");
    const video = player?.querySelector("video");
    if (!video) return;
    navigate("monitor");
    const expander = player.closest("details");
    if (expander) expander.open = true;
    pendingSeek?.abort();
    pendingSeek = new AbortController();
    const signal = pendingSeek.signal;
    const complete = () => {
      video.pause();
      video.currentTime = Math.min(time, video.duration);
      document.querySelector(".st-key-streetlight_cards")
        ?.dispatchEvent(new CustomEvent("select-streetlight", {detail: light}));
      player.scrollIntoView({block: "nearest", behavior: "instant"});
      video.focus({preventScroll: true});
    };
    if (video.readyState >= 1) complete();
    else video.addEventListener("loadedmetadata", complete, {once: true, signal});
  }

  function clickEvent(event) {
    const button = event.target.closest?.(".ss-events [data-seek],.ss-event-timeline [data-seek]");
    if (button) seek(Number(button.dataset.seek), button.dataset.lamp);
  }

  function componentEvent(event) {
    seek(event.detail.time, event.detail.light);
  }

  document.addEventListener("click", clickEvent);
  document.addEventListener("streetlight-seek", componentEvent);
  return () => {
    pendingSeek?.abort();
    document.removeEventListener("click", clickEvent);
    document.removeEventListener("streetlight-seek", componentEvent);
    topbar.remove();
  };
}
