"use strict";

// The cast: puts an agent's face together from the drawings in parts.js. An agent's hair
// and its style are chosen once, when it is made, and kept with it, so it has the same
// face for good, whatever it is renamed to; its coat and what it works at come from what
// it can do, so that can be told from the picture alone. A face is a still picture: it
// changes pose only when the agent's real state changes.
window.noir = window.noir || {};
window.noir.cast = (() => {
  const parts = window.castParts;
  const size = parts.size;
  const poses = Object.keys(parts.poses);
  const strips = new Map();
  const given = new Map();  // for an agent saved before faces were kept: the hair and style its name was given

  function number(text) {  // the same number for the same name, every time
    let n = 2166136261;
    for (const letter of text) n = Math.imul(n ^ letter.codePointAt(0), 16777619);
    return n >>> 0;
  }

  function pick(name, taken = []) {
    // A face for a new agent. The name picks, and steps on to the next one when another
    // agent already has that hair or that style, so agents are easy to tell apart.
    const n = number(name);
    const free = (all, has, from) => {
      const order = all.map((_, at) => all[(from + at) % all.length]);
      return order.find((one) => !taken.some((other) => other && other[has] === one)) || order[0];
    };
    return { hair: free(Object.keys(parts.hairs), "hair", n >>> 7), style: free(parts.styles, "style", n) };
  }

  function look(name, wear, kept) {
    const own = kept && parts.hairs[kept.hair] && parts.styles.includes(kept.style) ? kept : null;
    if (!own && !given.has(name)) given.set(name, pick(name, [...given.values()]));
    const { hair, style } = own || given.get(name);
    return { hair, style, coat: parts.coats[wear.coat] ? wear.coat : "noir", at: parts.prop[wear.at] ? wear.at : "laptop" };
  }

  function colours(worn) {
    const [dark, mid, light, eye] = parts.hairs[worn.hair];
    const [coatDark, coat, coatLight] = parts.coats[worn.coat];
    const inks = { ...parts.fixed, h: dark, H: mid, g: light, b: eye, j: coatDark, J: coat, l: coatLight };
    return Object.fromEntries(Object.entries(inks).map(([ink, hex]) => [ink, [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16))]));
  }

  function strip(worn) {
    // Every pose side by side in one picture, so a pose is only a place in it.
    const key = [worn.style, worn.hair, worn.coat, worn.at].join(" ");
    if (strips.has(key)) return strips.get(key);
    const canvas = document.createElement("canvas");
    canvas.width = size * poses.length;
    canvas.height = size;
    const paper = canvas.getContext("2d");
    const picture = paper.createImageData(canvas.width, size);
    const inks = colours(worn);
    poses.forEach((pose, at) => {
      const [eyes, mouth, drop, hands] = parts.poses[pose];
      const layers = [
        [parts.back[worn.style], drop], [parts.body, 0], [parts.head[worn.style], drop], [parts.eyes[eyes], drop],
        [parts.mouth[mouth], drop], [parts.prop[worn.at][hands] || parts.prop[worn.at].rest, 0],
      ];
      for (const [rows, down] of layers) {
        rows.forEach((row, y) => {
          if (y + down >= size) return;
          for (let x = 0; x < size; x++) {
            const ink = inks[row[x]];
            if (!ink) continue;
            const i = ((y + down) * canvas.width + at * size + x) * 4;
            picture.data[i] = ink[0]; picture.data[i + 1] = ink[1]; picture.data[i + 2] = ink[2]; picture.data[i + 3] = 255;
          }
        });
      }
    });
    paper.putImageData(picture, 0, 0);
    const address = canvas.toDataURL();
    strips.set(key, address);
    return address;
  }

  function dress(element, name, wear, scale = 1, kept = null) {
    // Give an element this agent's face. Its pose is set apart, with pose().
    element.classList.add("face");
    element.style.backgroundImage = `url(${strip(look(name, wear || {}, kept))})`;
    element.style.setProperty("--s", scale);
    if (!element.dataset.pose) element.dataset.pose = "idle";
    return element;
  }

  function pose(element, name) {
    if (element.dataset.pose !== name) element.dataset.pose = name;
  }

  return { dress, pose, look, pick, poses };
})();
