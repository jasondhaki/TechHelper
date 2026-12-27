// Copy code: buttons start hidden so they never show without JavaScript.
document.querySelectorAll("[data-copy]").forEach((button) => {
  if (!navigator.clipboard) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    const code = button.closest(".code-block").querySelector("code");
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Couldn't copy";
    }
    setTimeout(() => { button.textContent = "Copy code"; }, 2000);
  });
});

// Stop a double click from sending the same form twice.
document.querySelectorAll('form[method="post"]').forEach((form) => {
  form.addEventListener("submit", () => {
    form.querySelectorAll("button").forEach((button) => {
      button.dataset.label = button.textContent;
      button.dataset.locked = "";
      button.disabled = true;
      if (button.dataset.busy) button.textContent = button.dataset.busy;
    });
  });
});

// The Back button can restore a page with its buttons still disabled.
window.addEventListener("pageshow", () => {
  document.querySelectorAll("button[data-locked]").forEach((button) => {
    button.disabled = false;
    button.textContent = button.dataset.label;
    delete button.dataset.locked;
  });
});

// Character counter: <textarea data-counter maxlength="4000">
document.querySelectorAll("textarea[data-counter]").forEach((area) => {
  const counter = document.createElement("div");
  counter.className = "form-text";
  const update = () => { counter.textContent = `${area.value.length} of ${area.maxLength} characters`; };
  area.addEventListener("input", update);
  area.after(counter);
  update();
});
