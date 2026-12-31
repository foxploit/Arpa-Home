const API = "/api/v1/tuya";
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
  const arm = card.querySelector(".arm");
  const siren = card.querySelector(".toggle");
  const state = { arm_state: functions.arm_state, horn: functions.horn };

  const paint = () => {
    card.classList.toggle("on", online && state.arm_state === true);
    card.classList.toggle("offline", !online);
    arm.textContent = !online ? "⚠ Sin conexión" : state.arm_state ? "Armada" : "Desarmada";
    arm.title = state.arm_state ? "Pulsa para desarmar" : "Pulsa para armar";
    siren.setAttribute("aria-checked", state.horn === true);
    arm.disabled = siren.disabled = !online;
  };

  const change = async (key) => {
    const next = !state[key];
    arm.disabled = siren.disabled = true;
    pending++;
    changes++;
    try {
      await request(`${path}/${key}`, json("PUT", { value: next }));
      state[key] = next;
      $("#message").textContent = "";
    } catch (error) {
      $("#message").textContent = `${name}: ${error.message}`;
    } finally {
      pending--;
      paint();
    }
  };

  card.querySelector("h2").textContent = name;
  card.querySelector(".host").textContent = host;
  arm.onclick = () => change("arm_state");
  siren.onclick = () => change("horn");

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

  paint();
  return card;
}

async function load() {
  if (loading || pending) return;
  loading = true;
  const before = changes;
  try {
    const alarms = await request("/alarms");
    if (before !== changes) return;
    $("#alarms").replaceChildren(...alarms.map(createCard));
    $("#message").textContent = alarms.length ? "" : "No hay alarmas. Pulsa «Añadir alarma».";
  } catch (error) {
    $("#message").textContent = `No se pudo cargar la alarma: ${error.message}`;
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
    body.version = Number(body.version);
    await request("/add-alarm", json("POST", body));
    changes++;
    $("#dialog").close();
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
}, 10000);
