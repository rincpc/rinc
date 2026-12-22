// Sharp pixels (Rinc's screenshots, its logo): each of a picture's pixels a whole number of the screen's
// own (device pixels: CSS pixels times devicePixelRatio, 1.25 or 1.5 on many laptops), the same for
// every pixel, so none is drawn wider than the next or blurred between. Again as the window's size, the
// zoom or the screen it's on changes, and as each picture loads.
//   A grid of shots (.grid): two across, each as many device pixels a pixel as fit, the grid as wide as
// they make it (past the text's column, up to 1100 CSS pixels, more as the page's text grows in a wide
// window: its CSS), centered on whole device pixels; one across when two can't have one each, or the
// window's narrow (600 or under).
//   A picture on its own (img.sharp, and in the tutorials each picture in the page): the whole number
// nearest the size it's meant to show at (its own, or the tutorials' twice), never past its column.
// Where even one each won't fit, the page's own size stands (shrunk, as before)
(() => {
  const GAP = 24, WIDEST = 1100, TEXT = 17; // (at the page's text size, 17 px: more as it grows)
  const book = !!document.querySelector("#mdbook-content, .content main"); // (the tutorials, an mdbook)
  const grids = () => [...document.querySelectorAll(".grid")].filter(g => g.querySelector("img"));
  const singles = () => [...document.querySelectorAll(book ? ".content main img" : "img.sharp")];
  const fitGrid = (g, d) => {
    const imgs = [...g.querySelectorAll("img")], nat = imgs[0].naturalWidth, high = imgs[0].naturalHeight;
    g.removeAttribute("style"); imgs.forEach(i => i.removeAttribute("style"));
    if (!nat) return;
    const s = grow(), gap = GAP * s, room = Math.min(innerWidth - 40, WIDEST * s);
    let cols = innerWidth > 600 ? 2 : 1, k = Math.floor((room - gap * (cols - 1)) / cols * d / nat);
    if (k < 1 && cols === 2) { cols = 1; k = Math.floor(room * d / nat); }
    if (k < 1) return;
    const w = nat * k / d, width = cols * w + (cols - 1) * gap;
    g.style.gridTemplateColumns = `repeat(${cols}, ${w}px)`;
    g.style.width = width + "px";
    imgs.forEach(i => { i.style.width = w + "px"; i.style.height = high * k / d + "px"; i.style.aspectRatio = "auto"; });
    const left = g.getBoundingClientRect().left; // (centered in the window, its left edge on a device pixel)
    g.style.marginLeft = Math.round((innerWidth - width) / 2 * d) / d - left + "px";
  };
  const grow = () => { // (the page's text over its least, 17 px: its html's font-size, which grows with the window)
    const px = typeof getComputedStyle === "function" ? parseFloat(getComputedStyle(document.documentElement).fontSize) : 0;
    return book || !px ? 1 : Math.max(1, px / TEXT);
  };
  const fitOne = (i, d) => {
    i.removeAttribute("style");
    const nat = i.naturalWidth, high = i.naturalHeight, column = i.parentElement.clientWidth;
    if (!nat) return;
    const meant = book ? 2 * nat : i.getBoundingClientRect().width || nat; // (as its page sizes it)
    let k = Math.max(1, Math.round(Math.min(meant, column) * d / nat));
    while (k > 1 && nat * k / d > column) k--;
    if (nat * k / d > column) return;
    i.style.width = nat * k / d + "px"; i.style.height = high * k / d + "px"; i.style.maxWidth = "none"; i.style.imageRendering = "pixelated";
  };
  const sharp = () => {
    const d = devicePixelRatio || 1;
    singles().forEach(i => fitOne(i, d));
    grids().forEach(g => fitGrid(g, d));
  };
  const watchScale = () => matchMedia(`(resolution: ${devicePixelRatio}dppx)`).addEventListener("change", () => { sharp(); watchScale(); }, {once: true});
  const start = () => {
    document.querySelectorAll("img").forEach(i => { if (!i.complete) i.addEventListener("load", sharp); });
    addEventListener("resize", sharp);
    sharp(); watchScale();
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
