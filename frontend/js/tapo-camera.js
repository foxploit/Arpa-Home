const API = "/api/v1/tapo";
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

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

let loading = false;
let pending = 0;   // cambios en curso
let changes = 0;   // para descartar listas que se han quedado viejas

function createCard({ name, host, online, functions }) {
  const card = $("#card").content.firstElementChild.cloneNode(true);
  const path = "/" + encodeURIComponent(name);
  card.querySelector("h2").textContent = name;
  card.querySelector(".host").textContent = host;
  card.classList.add(online ? "on" : "offline");
  card.querySelector(".state").textContent = online ? "● Conectada" : "⚠ Sin conexión";

  for (const toggle of card.querySelectorAll(".toggle")) {
    const key = toggle.dataset.function;
    const value = functions[key];
    toggle.setAttribute("aria-checked", value === true);
    toggle.disabled = !online || value == null;

    toggle.onclick = async () => {
      const next = toggle.getAttribute("aria-checked") !== "true";
      toggle.disabled = true;
      pending++;
      changes++;
      try {
        await request(`${path}/${key}`, json("PUT", { value: next }));
        toggle.setAttribute("aria-checked", next);
        $("#message").textContent = "";
      } catch (error) {
        $("#message").textContent = `${name}: ${error.message}`;
      } finally {
        pending--;
        toggle.disabled = false;
      }
    };
  }

  card.querySelector(".delete").onclick = async () => {
    if (!confirm(`¿Eliminar "${name}"?`)) return;
    try {
      await request(path, { method: "DELETE" });
      changes++;
      card.remove();
    } catch (error) {
      $("#message").textContent = error.message;
    }
  };
  return card;
}

async function load() {
  if (loading || pending) return;
  loading = true;
  const before = changes;
  try {
    const cameras = await request("/cameras");
    if (before !== changes) return;
    $("#cameras").replaceChildren(...cameras.map(createCard));
    $("#message").textContent = cameras.length ? "" : "No hay cámaras. Pulsa «Añadir cámara».";
  } catch (error) {
    $("#message").textContent = `No se pudieron cargar las cámaras: ${error.message}`;
  } finally {
    loading = false;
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
  $("#save").disabled = true;
  try {
    const body = Object.fromEntries(new FormData(event.target));
    await request("/add-camera", json("POST", body));
    changes++;
    $("#dialog").close();
    // si hay una carga en marcha, la siguiente la recoge
    await load();
  } catch (error) {
    $("#form-error").textContent = error.message;
  } finally {
    $("#save").disabled = false;
  }
};

load();
setInterval(() => {
  if (!document.querySelector("details[open], dialog[open]")) load();
}, 15000);
