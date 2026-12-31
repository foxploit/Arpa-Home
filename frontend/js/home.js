const sections = [
  {
    id: "lights",
    url: "/api/v1/shelly/lights",
    one: "luz", many: "luces",
    offline: (item) => item.on === null,
    active: (item) => item.on === true,
    summary: (items, active) => `${active} ${active === 1 ? "encendida" : "encendidas"} de ${items.length}`,
  },
  {
    id: "cameras",
    url: "/api/v1/tapo/cameras",
    one: "cámara", many: "cámaras",
    offline: (item) => !item.online,
    active: () => false,
    summary: (items) => {
      const online = items.filter((item) => item.online).length;
      return `${online} ${online === 1 ? "conectada" : "conectadas"} de ${items.length}`;
    },
  },
  {
    id: "alarms",
    url: "/api/v1/tuya/alarms",
    one: "alarma", many: "alarmas",
    offline: (item) => !item.online,
    active: (item) => item.online && item.functions.arm_state === true,
    summary: (items, active) => {
      if (items.length > 1) return `${active} ${active === 1 ? "armada" : "armadas"} de ${items.length}`;
      if (!items[0].online) return "Estado desconocido";
      return active ? "🔒 Armada" : "Desarmada";
    },
  },
];

async function load(section) {
  if (section.loading) return;
  section.loading = true;
  const card = document.getElementById(section.id);
  const summary = card.querySelector(".summary");
  const warning = card.querySelector(".warning");

  try {
    const res = await fetch(section.url);
    if (!res.ok) throw new Error(`Error ${res.status}`);
    const items = await res.json();
    const active = items.filter(section.active).length;
    const offline = items.filter(section.offline).length;

    summary.textContent = items.length ? section.summary(items, active) : `No hay ${section.many}`;
    warning.textContent = `⚠ ${offline} ${offline === 1 ? section.one : section.many} sin conexión`;
    warning.hidden = offline === 0;
    card.classList.toggle("on", active > 0);
  } catch {
    summary.textContent = "No se pudo cargar";
    warning.hidden = true;
    card.classList.remove("on");
  } finally {
    section.loading = false;
  }
}

// Cada seccion carga por separado: una camara lenta no frena el resto
const refresh = () => sections.forEach(load);
refresh();
setInterval(refresh, 15000);
