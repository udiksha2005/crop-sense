// Authentication is disabled in this deployment.
// Forms and automatic redirects are intentionally disabled until real backend auth exists.
if (typeof document !== "undefined") {
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
    });
  });
}
