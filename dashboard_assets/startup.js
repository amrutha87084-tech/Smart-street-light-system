const logo = `<svg viewBox="0 0 44 48" aria-hidden="true">
  <path class="logo-beam" d="M24 15h11l6 24H17Z"/>
  <path class="logo-pole" d="M8 43V23C8 14 14 9 23 9" fill="none"
        stroke="currentColor" stroke-width="4.2" stroke-linecap="round"/>
  <path d="M20 7c6-2 13-2 18 1l2 2-2 3c-5 3-11 3-17 1l-4-3Z" fill="currentColor"/>
  <path d="M22 11c4-1 10-1 15-1l-2 2c-4 1-9 1-13-1Z" class="logo-lip"/>
</svg>`;

const lamp = `<svg viewBox="0 0 56 45" aria-hidden="true">
  <path class="beam" d="M27 12h17l10 31H18Z" fill="#f2df76" fill-opacity=".48"/>
  <path d="M15 43V21q0-8 11-11l13-4q5-1 6 2T40 12l-13 2" fill="none"
        stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path class="core" d="m28 13 14-3" stroke="#f2df76" stroke-width="2.8" stroke-linecap="round"/>
</svg>`;

export default function ({parentElement}) {
  const page = document.documentElement;
  if (page.hasAttribute("data-streetlight-started")) return;

  const splash = document.createElement("dialog");
  splash.className = "startup";
  splash.setAttribute("aria-labelledby", "startup-title");
  splash.setAttribute("aria-describedby", "startup-status");
  splash.innerHTML = `
    <div class="stage">
      <h1 id="startup-title">${logo}Streetlight</h1>
      <p id="startup-status">Preparing your workspace…</p>
      <div class="lamps">
        ${[0, 1, 2].map(index => `<div class="lamp" style="--index:${index}">${lamp}</div>`).join("")}
        <span class="wave"></span>
      </div>
      <div class="progress" role="progressbar" aria-label="Preparing workspace"></div>
    </div>`;

  splash.addEventListener("cancel", event => event.preventDefault());
  parentElement.append(splash);
  splash.showModal();
  page.setAttribute("data-streetlight-started", "");
  playStartup(splash);
}

async function playStartup(splash) {
  try {
    const lastCore = splash.querySelector(".lamp:last-of-type .core");
    const lighting = lastCore.getAnimations().find(animation => animation.animationName === "light-lamp");
    await lighting?.finished.catch(() => {});
    await new Promise(resolve => setTimeout(resolve, 2000));

    splash.classList.add("dismiss");
    const fade = splash.getAnimations().find(animation => animation.transitionProperty === "opacity");
    await fade?.finished.catch(() => {});
  } finally {
    splash.close();
    splash.remove();
  }
}
