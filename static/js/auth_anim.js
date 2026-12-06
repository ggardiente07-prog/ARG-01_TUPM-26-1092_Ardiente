document.addEventListener("DOMContentLoaded", () => {
  const card = document.querySelector(".auth-card-animated");
  const passwordFields = document.querySelectorAll('input[type="password"]');

  if (card) {
    card.addEventListener("pointermove", (event) => {
      const rect = card.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      card.style.transform = `perspective(900px) rotateX(${(-y * 1.5).toFixed(2)}deg) rotateY(${(x * 1.5).toFixed(2)}deg)`;
    });

    card.addEventListener("pointerleave", () => {
      card.style.transform = "";
    });
  }

  passwordFields.forEach((field) => {
    field.addEventListener("input", () => {
      field.classList.toggle("border-success", field.value.length >= 8);
    });
  });
});