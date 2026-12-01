// Full-size image viewer: click any zoomable image, use arrows to move through
// the images on the page, Esc or the × to close. No libraries.
(() => {
  const dialog = document.querySelector("dialog.viewer");
  if (!dialog || typeof dialog.showModal !== "function") return; // links still open the full image
  const view = dialog.querySelector("img");
  const links = [...document.querySelectorAll("a.zoom")];
  let index = 0;

  const show = (i) => {
    index = (i + links.length) % links.length;
    const img = links[index].querySelector("img");
    view.src = (img && img.dataset.full) || links[index].getAttribute("href");
    view.alt = img ? img.alt : "";
  };

  links.forEach((link, i) => {
    link.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      show(i);
      dialog.showModal();
    });
  });

  dialog.querySelector(".viewer-close").addEventListener("click", () => dialog.close());
  dialog.querySelector(".viewer-prev").addEventListener("click", () => show(index - 1));
  dialog.querySelector(".viewer-next").addEventListener("click", () => show(index + 1));
  dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
  });
  dialog.addEventListener("close", () => { view.removeAttribute("src"); });

  if (links.length < 2) {
    dialog.querySelector(".viewer-prev").hidden = true;
    dialog.querySelector(".viewer-next").hidden = true;
  }
})();
