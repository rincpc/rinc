// Sharp pixels (Rinc's screenshots, its logo): each of a picture's pixels a whole number of the screen's
// own (device pixels: CSS pixels times devicePixelRatio, 1.25 or 1.5 on many laptops), the same for
// every pixel, so none is drawn wider than the next or blurred between. Again as the window's size, the
// zoom or the screen it's on changes, and as each picture loads.
//   A grid of shots (.grid): two across, each as many device pixels a pixel as fit in 80% of the window (up
// to 1400 CSS pixels), centered on whole device pixels; one across, as wide as fits, when two can't have
// one each, or the window's narrow (600 or under).
//   The page's text (the site's pages, not the tutorials) grows to match: its column as wide as such a grid
// of Rinc's 320-pixel screens, so the text and the shots keep their proportions on any screen, at any
// system scaling or zoom; never under its CSS's 17 px (a phone's, a small window's: as they were).
//   A picture on its own (img.sharp, and in the tutorials each picture in the page): the whole number
// nearest the size it's meant to show at (its own, or the tutorials' twice), never past its column.
// Where even one each won't fit, the page's own size stands (shrunk, as before)
(() => {
  const GAP = 24, WIDEST = 1400, SHARE = 0.8, TEXT = 17, SCREEN = 320;
  const COLUMN = 49.41; // (main's text, in rem: its max-width, 51.765, less its padding)
  const book = !!document.querySelector("#mdbook-content, .content main"); // (the tutorials, an mdbook)
  const grids = () => [...document.querySelectorAll(".grid")].filter(g => g.querySelector("img"));
  const singles = () => [...document.querySelectorAll(book ? ".content main img" : "img.sharp")];
  // the grid for shots nat wide: its columns, each one's width and the grid's; or null, if none fits
  const layout = (nat, d) => {
    let cols = innerWidth > 600 ? 2 : 1;
    const room = cols === 2 ? Math.min(innerWidth - 40, innerWidth * SHARE, WIDEST) : innerWidth - 40;
    let k = Math.floor((room - GAP * (cols - 1)) / cols * d / nat);
    if (k < 1 && cols === 2) { cols = 1; k = Math.floor((innerWidth - 40) * d / nat); }
    return k < 1 ? null : { cols, w: nat * k / d, width: cols * nat * k / d + (cols - 1) * GAP };
  };
  const fitText = d => { // (the text's column as wide as a grid of Rinc's screens would be)
    const root = document.documentElement.style;
    root.fontSize = "";
    if (book) return;
    const g = layout(SCREEN, d);
    if (g && g.width / COLUMN > TEXT) root.fontSize = g.width / COLUMN + "px";
  };
  const fitGrid = (g, d) => {
    const imgs = [...g.querySelectorAll("img")], nat = imgs[0].naturalWidth, high = imgs[0].naturalHeight;
    g.removeAttribute("style"); imgs.forEach(i => i.removeAttribute("style"));
    if (!nat) return;
    const at = layout(nat, d);
    if (!at) return;
    const { cols, w, width } = at;
    g.style.gridTemplateColumns = `repeat(${cols}, ${w}px)`;
    g.style.gap = GAP + "px";
    g.style.width = width + "px";
    imgs.forEach(i => { i.style.width = w + "px"; i.style.height = high * w / nat + "px"; i.style.aspectRatio = "auto"; });
    const left = g.getBoundingClientRect().left; // (centered in the window, its left edge on a device pixel)
    g.style.marginLeft = Math.round((innerWidth - width) / 2 * d) / d - left + "px";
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
    fitText(d); // (first: the column, the logo's size and the grid's place follow it)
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
