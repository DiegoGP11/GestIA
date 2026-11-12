(function () {
  const $ = (s) => document.querySelector(s);

  const PLANES = {
    inicio: { nombre: "Inicio", precio: "S/ 0", per: "para empezar",
      items: ["1 usuario", "Hasta 50 productos", "Registro de ventas e inventario", "Soporte por correo"] },
    negocio: { nombre: "Negocio", precio: "S/ 39", per: "al mes",
      items: ["Hasta 5 usuarios", "Productos ilimitados", "Carga masiva desde Excel", "Asistente con IA", "Alertas de stock bajo"] },
    pro: { nombre: "Pro", precio: "S/ 89", per: "al mes",
      items: ["Usuarios ilimitados", "Todo lo del plan Negocio", "Predicciones de reposición", "Recomendaciones personalizadas", "Soporte prioritario"] },
  };

  function abrir(id) {
    document.querySelectorAll("dialog[open]").forEach((d) => d.close());
    $("#" + id).showModal();
  }
  document.querySelectorAll("[data-abrir]").forEach((b) =>
    b.addEventListener("click", () => abrir(b.dataset.abrir)));
  document.querySelectorAll("dialog").forEach((d) => {
    d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
    d.querySelectorAll("[data-cerrar]").forEach((b) => b.addEventListener("click", () => d.close()));
  });

  document.querySelectorAll("[data-plan]").forEach((b) =>
    b.addEventListener("click", () => {
      const p = PLANES[b.dataset.plan];
      $("#plan-nombre").textContent = "Plan " + p.nombre;
      $("#plan-precio").textContent = p.precio;
      $("#plan-per").textContent = p.per;
      $("#plan-items").innerHTML = p.items.map((i) => "<li>" + i + "</li>").join("");
      abrir("dlg-plan");
    }));

  $("#form-login").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = $("#msg-login");
    msg.className = "mensaje";
    msg.textContent = "Ingresando...";
    try {
      const r = await api("/login", {
        method: "POST",
        body: JSON.stringify({ email: $("#l-email").value.trim(), password: $("#l-pass").value }),
      });
      guardarToken(r.access_token);
      location.href = "panel.html";
    } catch (err) {
      msg.textContent = err.message;
    }
  });

  $("#form-registro").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = $("#msg-registro");
    msg.className = "mensaje";
    msg.textContent = "Creando tu cuenta...";
    const email = $("#r-email").value.trim();
    const password = $("#r-pass").value;
    try {
      await api("/registro", {
        method: "POST",
        body: JSON.stringify({ nombre_negocio: $("#r-negocio").value.trim(), email, password }),
      });
      const r = await api("/login", { method: "POST", body: JSON.stringify({ email, password }) });
      guardarToken(r.access_token);
      location.href = "panel.html";
    } catch (err) {
      msg.textContent = err.message;
    }
  });

  if (token()) {
    $("#nav-actions").innerHTML = '<a class="btn primary" href="panel.html">Ir a mi panel</a>';
  }

  const hero = $("#inicio");
  const nav = $("#nav");
  const pars = document.querySelectorAll("[data-par]");
  let pendiente = false;

  function frame() {
    const y = window.scrollY;
    const p = Math.min(1, y / (hero.offsetHeight * 0.7));
    hero.style.setProperty("--p", p.toFixed(3));
    pars.forEach((el) => { el.style.transform = "translate3d(0," + y * el.dataset.par + "px,0)"; });
    nav.classList.toggle("solid", y > 24);
    pendiente = false;
  }
  window.addEventListener("scroll", () => {
    if (!pendiente) { pendiente = true; requestAnimationFrame(frame); }
  }, { passive: true });
  frame();

  const io = new IntersectionObserver((entradas) => {
    entradas.forEach((en) => {
      if (!en.isIntersecting) return;
      const el = en.target;
      el.classList.add("visto");
      io.unobserve(el);
      setTimeout(() => el.classList.remove("rev", "visto"), 1400);
    });
  }, { threshold: 0.15 });
  document.querySelectorAll(".rev").forEach((el) => io.observe(el));

  document.querySelectorAll(".tilt").forEach((c) => {
    c.addEventListener("pointermove", (e) => {
      if (c.classList.contains("rev")) return;
      const r = c.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      c.style.transform = "perspective(800px) rotateY(" + x * 10 + "deg) rotateX(" + -y * 10 + "deg) translateY(-4px)";
    });
    c.addEventListener("pointerleave", () => { c.style.transform = ""; });
  });
})();