(function () {
  document.querySelectorAll('input[type="checkbox"][aria-label="Show password"]').forEach(toggle => {
    const container = toggle.closest(".password");
    const password = container && container.querySelector("input.secret");
    if (!password) return;

    toggle.addEventListener("change", () => {
      password.type = toggle.checked ? "text" : "password";
    });
  });
}());
