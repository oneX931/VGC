const root = document.documentElement;
const head = document.querySelector(".head");
const burger = document.querySelector(".burger");

if (root.classList.contains("anim")) {
  const observer = new IntersectionObserver(
    (entries) => {
      entries
        .filter((entry) => entry.isIntersecting)
        .forEach((entry, index) => {
          entry.target.style.animationDelay = `${Math.min(index, 5) * 80}ms`;
          entry.target.classList.add("shown");
          observer.unobserve(entry.target);
        });
    },
    { threshold: 0.1 }
  );
  document.querySelectorAll(".tile, .review, .qa, .form, .extras").forEach((item) => observer.observe(item));
}

document.querySelector(".theme").addEventListener("click", () => {
  const next = root.dataset.theme === "dark" ? "light" : "dark";
  root.dataset.theme = next;
  try {
    localStorage.setItem("theme", next);
  } catch (error) {}
});

burger.addEventListener("click", () => {
  burger.setAttribute("aria-expanded", head.classList.toggle("open"));
});

document.querySelectorAll("[data-dialog]").forEach((button) => {
  button.addEventListener("click", () => document.getElementById(button.dataset.dialog).showModal());
});

document.querySelectorAll("dialog").forEach((dialog) => {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
});

const form = document.getElementById("request-form");

if (form) {
  const status = form.querySelector(".status");
  const submit = form.querySelector("button[type=submit]");
  const phone = form.elements.phone;

  const national = (value) => {
    let digits = value.replace(/\D/g, "");
    if (digits.startsWith("375")) digits = digits.slice(3);
    if (digits.length > 9 && digits.startsWith("375")) digits = digits.slice(3);
    if (digits.length > 9 && digits.startsWith("80")) digits = digits.slice(2);
    return digits.slice(0, 9);
  };

  const format = (digits) => {
    const [a, b, c, d] = [digits.slice(0, 2), digits.slice(2, 5), digits.slice(5, 7), digits.slice(7, 9)];
    return `+375 ${a}${b ? " " + b : ""}${c ? "-" + c : ""}${d ? "-" + d : ""}`;
  };

  const update = () => {
    const digits = national(phone.value);
    phone.value = format(digits);
    phone.setCustomValidity(digits.length === 9 ? "" : "Введите номер полностью, например +375 29 123-45-67");
  };

  phone.addEventListener("input", update);
  phone.addEventListener("change", update);
  phone.addEventListener("focus", () => {
    requestAnimationFrame(() => phone.setSelectionRange(phone.value.length, phone.value.length));
  });
  update();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (document.body.hasAttribute("data-demo")) {
      status.className = "status ok";
      status.textContent = "Демо-версия: заявка не отправлена. На рабочем сайте она придёт в Telegram.";
      return;
    }
    submit.disabled = true;
    status.className = "status";
    status.textContent = "Отправляем…";
    try {
      const response = await fetch("/api/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      const result = await response.json();
      status.classList.add(result.ok ? "ok" : "err");
      status.textContent = result.ok ? "Спасибо! Заявка отправлена, мы скоро свяжемся с вами." : result.error;
      if (result.ok) {
        form.reset();
        update();
      }
    } catch (error) {
      status.classList.add("err");
      status.textContent = "Нет связи с сервером. Попробуйте позже или позвоните нам.";
    }
    submit.disabled = false;
  });
}
