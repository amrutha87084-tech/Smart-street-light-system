const landscape=(night)=>'<svg class="scene" viewBox="0 0 100 59" aria-hidden="true">'
  +'<rect width="100" height="59" rx="7" fill="'+(night?'#142250':'#c9e5fa')+'"/>'
  + (night
    ? '<g class="nightDisc"><path d="M68 31a9 9 0 0 1-11-10 9 9 0 1 0 11 10Z" fill="#f9e984"/></g><g class="sceneStars" fill="#f7f0ba"><circle cx="27" cy="21" r="1.1"/><circle cx="72" cy="14" r="1.3"/><path d="M41 13v7m-3.5-3.5h7" stroke="#f7f0ba" stroke-width=".7"/></g>'
    : '<g class="sunDisc"><circle cx="50" cy="22" r="8" fill="#ffda61"/><g class="rays" style="transform-box:fill-box;transform-origin:center" stroke="#f1bb39" stroke-width="1.2" stroke-linecap="round"><path d="M50 9v3m0 20v3M37 22h3m20 0h3m-22-9 2 2m14 14 2 2m0-18-2 2m-14 14-2 2"/></g></g><path class="sceneCloud" d="M13 20h14c0-3-5-5-7-4-1-2-6 0-7 4Z" fill="#fff" fill-opacity=".73"/>')
  +'<path d="M0 52c18-13 28-14 45-2 16-15 29-18 55-1v10H0Z" fill="'+(night?'#22366f':'#68a7d2')+'"/><path d="M0 57c28-8 40-8 63-2 11-4 22-7 37-2v6H0Z" fill="'+(night?'#111d49':'#356b9d')+'"/>'
  +'<path d="M18 56v-9q0-3 5-4m53 13v-9q0-3 5-4" stroke="'+(night?'#b0bddb':'#2f5374')+'" stroke-width="1.35" fill="none"/>'
  +(night?'<path class="previewBeams" d="m23 43 7 10H20Zm58 0 7 10H78Z" fill="#ffec79" fill-opacity=".60"/>':'')+'</svg>';

const markup = `<div class="mode" role="radiogroup" aria-label="Operating mode">
  <button type="button" role="radio" data-choice="Day">${landscape(false)}<span>Day</span></button>
  <button type="button" role="radio" data-choice="Night">${landscape(true)}<span>Night</span></button>
</div>`;

export default function ({parentElement, data, setStateValue}) {
  let control = parentElement.querySelector(".mode");
  const fresh = !control;
  if (fresh) {
    parentElement.innerHTML = markup;
    // The sidebar component mounts in its own shadow root.
    const style = document.createElement("style");
    style.textContent = data.style;
    parentElement.prepend(style);
    control = parentElement.querySelector(".mode");
  }
  const buttons = [...control.querySelectorAll("button")];
  const render = (mode) => {
    control.dataset.mode = mode;
    for (const button of buttons) {
      const selected = button.dataset.choice === mode;
      button.setAttribute("aria-checked", String(selected));
      button.tabIndex = selected ? 0 : -1;
      button.disabled = Boolean(data.busy);
    }
  };
  render(data.mode);

  function choose(button, moveFocus = false) {
    const choice = button.dataset.choice;
    if (data.busy || choice === control.dataset.mode) return;
    render(choice);
    if (moveFocus) button.focus();
    setStateValue("mode", choice);
  }
  for (const [index, button] of buttons.entries()) {
    button.onclick = () => choose(button);
    button.onkeydown = (event) => {
      const target = {ArrowLeft:1-index, ArrowRight:1-index, ArrowUp:1-index,
                      ArrowDown:1-index, Home:0, End:1}[event.key];
      if (target === undefined) return;
      event.preventDefault();
      choose(buttons[target], true);
    };
  }
}
