const API = "/api/v1/shelly";
const $ = (selector) => document.querySelector(selector);

async function request(path, options) {
  const res = await fetch(API + path, options);
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : `Error ${res.status}`);
  }
  return data;
}

function paint(card, on) {
  const offline = on === null;
  const toggle = card.querySelector(".switch");
  card.classList.toggle("on", on === true);
  card.classList.toggle("offline", offline);
  toggle.disabled = offline;
  toggle.setAttribute("aria-checked", on === true);
  card.querySelector(".state").textContent =
    offline ? "⚠ Sin conexión" : on ? "Encendida" : "Apagada";
}

function createCard({ name, host, on }) {
  const card = $("#card").content.firstElementChild.cloneNode(true);
  const path = "/" + encodeURIComponent(name);
  const toggle = card.querySelector(".switch");
  card.querySelector("h2").textContent = name;
  card.querySelector(".host").textContent = host;
  toggle.setAttribute("aria-label", name);
  paint(card, on);

  toggle.onclick = async () => {
    toggle.disabled = true;
    try {
      const status = await request(path + "/toggle", { method: "POST" });
      paint(card, status.output);
    } catch (error) {
      $("#message").textContent = `${name}: ${error.message}`;
      paint(card, null);
    }
  };

  card.querySelector(".delete").onclick = async () => {
    if (!confirm(`¿Eliminar "${name}"?`)) return;
    try {
      await request(path, { method: "DELETE" });
      await load();
    } catch (error) {
      $("#message").textContent = error.message;
    }
  };
  return card;
}

let busy = false;
async function load() {
  if (busy) return;
  busy = true;
  try {
    const lights = await request("/lights");
    $("#lights").replaceChildren(...lights.map(createCard));
    $("#message").textContent = lights.length ? "" : "No hay luces. Pulsa «Añadir luz».";
  } catch (error) {
    $("#message").textContent = `No se pudieron cargar las luces: ${error.message}`;
  } finally {
    busy = false;
  }
}

$("#open-add").onclick = () => {
  $("#form").reset();
  $("#form-error").textContent = "";
  $("#dialog").showModal();
};
$("#cancel").onclick = () => $("#dialog").close();

$("#form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    await request("/add-light", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(event.target))),
    });
    $("#dialog").close();
    await load();
  } catch (error) {
    $("#form-error").textContent = error.message;
  }
};

load();
// Refresca por si la luz se enciende desde el interruptor físico
setInterval(() => {
  if (!document.querySelector("details[open], dialog[open]")) load();
}, 10000);
