"use strict";
// For the mockups only. Puts the app's real agent faces (concierge/ui/workspace/web/parts.js and
// cast.js, loaded before this file) on any element that asks for one:
//   <span data-face="Writer" data-pose="work" data-scale="1"></span>
// data-face: Web Scout | Research Analyst | Writer | Checker
// data-pose: idle | work | glad | ask | sleep      data-scale: 1 is 40px; 0.6, 1.5, 2 also read well
(() => {
  const CREW = {
    "Web Scout": { look: { style: "buns", hair: "teal" }, wear: { coat: "mint", at: "globe" } },
    "Research Analyst": { look: { style: "long", hair: "black" }, wear: { coat: "sky", at: "books" } },
    "Writer": { look: { style: "bob", hair: "blonde" }, wear: { coat: "lilac", at: "board" } },
    "Checker": { look: { style: "pony", hair: "silver" }, wear: { coat: "sage", at: "page" } },
  };
  const PLACE = { idle: "0", work: "33.3333%", glad: "66.6667%", ask: "83.3333%", sleep: "100%" };
  const style = document.createElement("style");
  style.textContent = ".face{display:block;flex:none;width:calc(40px*var(--s,1));height:calc(40px*var(--s,1));background-repeat:no-repeat;background-size:700% 100%;image-rendering:pixelated}";
  document.head.append(style);
  function dress() {
    for (const one of document.querySelectorAll("[data-face]")) {
      const who = CREW[one.dataset.face] || CREW.Writer;
      window.noir.cast.dress(one, one.dataset.face, who.wear, Number(one.dataset.scale || 1), who.look);
      one.style.backgroundPosition = `${PLACE[one.dataset.pose] || "0"} 0`;
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", dress); else dress();
  window.noirFaces = dress;
})();
