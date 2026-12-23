const slides = Array.from(document.querySelectorAll("section"));
const previous = document.querySelector("#prev"),
  nextSlide = document.querySelector("#next");
let index = 0;
function show(n) {
  index = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((slide, i) => slide.classList.toggle("current", i === index));
  document.querySelector("output").textContent =
    index + 1 + " / " + slides.length;
  previous.disabled = index === 0;
  nextSlide.disabled = index === slides.length - 1;
  window.scrollTo(0, 0);
}
previous.onclick = () => show(index - 1);
nextSlide.onclick = () => show(index + 1);
document.onkeydown = (e) => {
  if (e.key === "ArrowRight") show(index + 1);
  if (e.key === "ArrowLeft") show(index - 1);
};
show(0);
