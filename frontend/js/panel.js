(async function () {
  if (!token()) { location.href = "/"; return; }
  document.getElementById("salir").addEventListener("click", cerrarSesion);
  const filas = document.getElementById("filas");

  try {
    const [yo, productos] = await Promise.all([api("/yo"), api("/productos")]);
    document.getElementById("negocio").textContent = yo.negocio || "Mi negocio";
    document.getElementById("rol").textContent = yo.rol === "dueno" ? "Dueño" : "Trabajador";
    document.getElementById("saludo").textContent = "Bienvenido a " + (yo.negocio || "tu negocio");

    const bajos = productos.filter((p) => Number(p.stock) <= Number(p.stock_minimo));
    const unidades = productos.reduce((a, p) => a + Number(p.stock), 0);
    document.getElementById("k-prod").textContent = productos.length;
    document.getElementById("k-bajo").textContent = bajos.length;
    document.getElementById("k-uni").textContent = unidades.toLocaleString("es-PE");

    if (!productos.length) {
      filas.innerHTML = '<tr><td colspan="7" class="vacio">Aún no tienes productos. Pronto podrás cargarlos desde Excel o añadirlos manualmente.</td></tr>';
      return;
    }
    filas.innerHTML = productos.map((p) => {
      const bajo = Number(p.stock) <= Number(p.stock_minimo);
      return "<tr><td>" + esc(p.codigo || "—") + "</td><td>" + esc(p.nombre) + "</td><td>" +
        esc(p.categoria || "—") + "</td><td>" + esc(p.unidad) + "</td><td>S/ " +
        Number(p.precio_venta).toFixed(2) + "</td><td>" + Number(p.stock) + "</td><td>" +
        '<span class="etiqueta ' + (bajo ? "bajo" : "ok") + '">' + (bajo ? "Stock bajo" : "Normal") + "</span></td></tr>";
    }).join("");
  } catch (err) {
    filas.innerHTML = '<tr><td colspan="7" class="vacio">' + esc(err.message) + "</td></tr>";
  }
})();