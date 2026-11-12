function guardarToken(t) { sessionStorage.setItem("token", t); }
function token() { return sessionStorage.getItem("token"); }
function cerrarSesion() { sessionStorage.removeItem("token"); location.href = "/"; }
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function api(ruta, opciones = {}) {
  const headers = { "Content-Type": "application/json", ...(opciones.headers || {}) };
  if (token()) headers["Authorization"] = "Bearer " + token();
  const r = await fetch(ruta, { ...opciones, headers });
  const datos = await r.json().catch(() => ({}));
  if (r.status === 401 && ruta !== "/login" && token()) cerrarSesion();
  if (!r.ok) {
    const d = datos.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? "Revisa los datos ingresados" : "Error " + r.status);
  }
  return datos;
}