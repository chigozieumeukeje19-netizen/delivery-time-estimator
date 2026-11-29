// Pronto: runs the delivery time model in the browser and drives the UI.
(function () {
  // Nigerian cities and areas. "model" is the similar-sized city from the training data
  // that each one borrows for the model's city setting (less than 1% of its decisions).
  const NG = {
    lagos: { name: "Lagos", model: "MUM", areas: [
      ["Lekki Phase 1 · Admiralty Way", 6.4474, 3.4720], ["Victoria Island · Adeola Odeku", 6.4316, 3.4185],
      ["Ikoyi · Awolowo Road", 6.4500, 3.4320], ["Yaba · Herbert Macaulay Way", 6.5095, 3.3711],
      ["Surulere · Adeniran Ogunsanya", 6.4938, 3.3561], ["Ikeja · Allen Avenue", 6.6018, 3.3515],
      ["Maryland", 6.5713, 3.3667], ["Gbagada", 6.5543, 3.3895], ["Ajah", 6.4698, 3.5852], ["Festac Town", 6.4667, 3.2833],
    ], from: 0, to: 3 },
    abuja: { name: "Abuja", model: "BANG", areas: [
      ["Wuse II · Aminu Kano Crescent", 9.0800, 7.4700], ["Maitama", 9.0882, 7.4934], ["Garki", 9.0371, 7.4895],
      ["Asokoro", 9.0392, 7.5294], ["Jabi", 9.0657, 7.4239], ["Utako", 9.0700, 7.4400], ["Gwarinpa", 9.1099, 7.4083], ["Lugbe", 8.9800, 7.3800],
    ], from: 0, to: 6 },
    ph: { name: "Port Harcourt", model: "CHEN", areas: [
      ["Old GRA", 4.7900, 7.0100], ["GRA Phase 2", 4.8156, 7.0049], ["Trans Amadi", 4.8180, 7.0390],
      ["Rumuola", 4.8396, 6.9978], ["D-Line", 4.8085, 7.0070], ["Rumuokoro", 4.8700, 6.9970],
    ], from: 1, to: 2 },
    ibadan: { name: "Ibadan", model: "PUNE", areas: [
      ["Bodija", 7.4335, 3.9150], ["University of Ibadan", 7.4443, 3.8998], ["Dugbe", 7.3876, 3.8851],
      ["Ring Road", 7.3613, 3.8840], ["Challenge", 7.3400, 3.8800], ["Mokola", 7.4040, 3.8900],
    ], from: 0, to: 2 },
    enugu: { name: "Enugu", model: "COIMB", areas: [
      ["Independence Layout", 6.4520, 7.5100], ["New Haven", 6.4400, 7.5050], ["GRA", 6.4550, 7.4950],
      ["Trans Ekulu", 6.4750, 7.5050], ["Uwani", 6.4300, 7.4900],
    ], from: 0, to: 3 },
    kano: { name: "Kano", model: "JAP", areas: [
      ["Nassarawa GRA", 12.0030, 8.5470], ["Sabon Gari", 12.0080, 8.5310], ["Bompai", 12.0150, 8.5550],
      ["Fagge", 12.0100, 8.5150], ["Gyadi-Gyadi", 11.9800, 8.5300],
    ], from: 0, to: 1 },
  };
  const areaName = (s) => s.split(" · ")[0];

  // Hours the model saw in training: midnight and 8 AM to 11 PM
  const HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 0];
  const TRAFFIC_LABEL = { Low: "Light", Medium: "Moderate", High: "Heavy", Jam: "Jam" };
  const WEATHER_LABEL = { Sunny: "Sunny", Cloudy: "Cloudy", Windy: "Windy", Fog: "Fog", Stormy: "Stormy", Sandstorms: "Sandstorm" };
  const NICE_FEATURE = {
    rider_rating: "Rider rating", traffic: "Traffic", weather: "Weather", multiple_deliveries: "Stacked drops",
    distance_km: "Distance", rider_age: "Rider age", vehicle_condition: "Vehicle condition", festival: "Festival day",
    city_code: "City", order_hour: "Time of day", city_type: "Area type",
  };

  const $ = (s) => document.querySelector(s);
  const form = $("#form");
  let model = null, meta = null, map = null, restPin = null, homePin = null;

  const state = {
    city: "lagos", fromArea: 0, toArea: 3, distance_km: 5,
    order_type: "Meal", order_hour: defaultHour(), weekday: (new Date().getDay() + 6) % 7,
    multiple_deliveries: 0, traffic: "Low", weather: "Sunny", city_type: "Metropolitian", festival: "No",
    rider_rating: 4.7, rider_age: 30, vehicle: "motorcycle", vehicle_condition: 2,
  };
  const TYPICAL = { ...state };

  function defaultHour() {
    const h = new Date().getHours();
    return HOURS.includes(h) ? h : 19;
  }
  function fmtHour(h) {
    if (h === 0) return "12 AM";
    if (h === 12) return "12 PM";
    return h < 12 ? `${h} AM` : `${h - 12} PM`;
  }

  // ---------- Model ----------
  function toRow(s) {
    const c = model.categories;
    const code = (f, v) => { const i = c[f].indexOf(v); return i === -1 ? c[f].indexOf("Unknown") : i; };
    const vals = {
      distance_km: s.distance_km, order_hour: s.order_hour, weekday: s.weekday, is_weekend: s.weekday >= 5 ? 1 : 0,
      rider_age: s.rider_age, rider_rating: s.rider_rating, vehicle_condition: s.vehicle_condition,
      multiple_deliveries: s.multiple_deliveries,
      weather: code("weather", s.weather), traffic: code("traffic", s.traffic), order_type: code("order_type", s.order_type),
      vehicle: code("vehicle", s.vehicle), festival: code("festival", s.festival), city_type: code("city_type", s.city_type),
      city_code: code("city_code", NG[s.city] ? NG[s.city].model : s.city),
    };
    return model.features.map((f) => vals[f]);
  }
  function predict(s) {
    const r = toRow(s);
    const est = TreeModel.scoreForest(model.estimate, r);
    const lo = TreeModel.scoreForest(model.low, r);
    const hi = TreeModel.scoreForest(model.high, r);
    return { est, lo: Math.min(lo, est), hi: Math.max(hi, est) };
  }

  // What-if breakdown: how much each factor adds compared with an ideal version of it
  const IDEAL = { traffic: "Low", weather: "Sunny", multiple_deliveries: 0, rider_rating: 4.9, vehicle_condition: 2, festival: "No" };
  function describe(f, s) {
    switch (f) {
      case "traffic": return `<b>${TRAFFIC_LABEL[s.traffic]}</b> traffic`;
      case "weather": return `<b>${WEATHER_LABEL[s.weather]}</b> weather`;
      case "multiple_deliveries": return `<b>${s.multiple_deliveries}</b> other ${s.multiple_deliveries === 1 ? "drop" : "drops"} on the trip`;
      case "rider_rating": return `Rider rated <b>${s.rider_rating.toFixed(1)}</b>`;
      case "vehicle_condition": return `Vehicle in <b>${["poor", "fair", "good", "great"][s.vehicle_condition]}</b> shape`;
      case "festival": return `<b>Festival</b> day`;
    }
  }
  function breakdown(s, base) {
    const items = [];
    for (const [f, v] of Object.entries(IDEAL)) {
      if (s[f] === v) continue;
      const d = base - predict({ ...s, [f]: v }).est;
      if (Math.abs(d) >= 0.5) items.push({ f, d });
    }
    return items.sort((a, b) => Math.abs(b.d) - Math.abs(a.d));
  }

  // ---------- Render ----------
  const RING = 2 * Math.PI * 52;
  function clock(min) {
    const t = new Date(Date.now() + min * 60000);
    return t.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }
  function render() {
    if (!model) return;
    const { est, lo, hi } = predict(state);
    const m = Math.round(est), l = Math.round(lo), h = Math.round(hi);

    $("#tracker").dataset.state = "ready";
    $("#etaMin").textContent = m;
    $("#etaWindow").textContent = `${clock(l)} to ${clock(h)}`;
    $("#rangeText").textContent = `${l} to ${h} min`;
    $("#ebMin").textContent = `${m} min`;
    $("#ebWin").textContent = `${clock(l)} to ${clock(h)}`;
    $("#ringFg").style.strokeDashoffset = RING * (1 - Math.min(est, 60) / 60);

    const scale = (v) => `${Math.max(0, Math.min(100, ((v - 10) / 50) * 100))}%`;
    const fill = $("#rangeFill");
    fill.style.left = scale(lo);
    fill.style.width = `calc(${scale(hi)} - ${scale(lo)})`;
    $("#rangeMark").style.left = scale(est);

    const slow = est >= 35;
    const pill = $("#statusPill");
    pill.classList.toggle("slow", slow);
    pill.querySelector("span").textContent = slow ? "Busy right now" : "On time";
    const c = NG[state.city];
    $("#trackRestaurant").textContent = state.pinned
      ? `${c.name} · ${state.distance_km.toFixed(1)} km`
      : `${areaName(c.areas[state.fromArea][0])} to ${areaName(c.areas[state.toArea][0])} · ${state.distance_km.toFixed(1)} km`;

    const items = breakdown(state, est);
    $("#whyList").innerHTML = items.length
      ? items.slice(0, 5).map(({ f, d }) =>
          `<li><span class="f">${describe(f, state)}</span><span class="delta ${d > 0 ? "up" : "down"}">${d > 0 ? "+" : "−"}${Math.abs(d).toFixed(0)} min</span></li>`).join("")
      : `<li class="empty">Nothing is slowing this order down. It's close to as fast as it gets for this distance.</li>`;
  }

  // ---------- Map ----------
  function haversine(a, b) {
    const R = 6371, toR = (x) => (x * Math.PI) / 180;
    const dLat = toR(b[0] - a[0]), dLon = toR(b[1] - a[1]);
    const s = Math.sin(dLat / 2) ** 2 + Math.cos(toR(a[0])) * Math.cos(toR(b[0])) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(s));
  }
  function pinIcon(cls, path) {
    return L.divIcon({
      className: "", iconSize: [36, 36], iconAnchor: [4, 36],
      html: `<div class="pin ${cls}"><svg width="16" height="16" viewBox="0 0 24 24" fill="#fff">${path}</svg></div>`,
    });
  }
  const REST_PATH = '<path d="M7 2v8a2 2 0 0 0 2 2v10h2V12a2 2 0 0 0 2-2V2h-1.5v6h-1V2h-1v6h-1V2zm9 0c-1.7 0-3 2-3 5v6h2v9h2V2z"/>';
  const HOME_PATH = '<path d="M12 3 2 11h3v10h5v-6h4v6h5V11h3z"/>';
  let routeLine = null;

  function updateDistance() {
    if (restPin && homePin) {
      state.distance_km = haversine(
        [restPin.getLatLng().lat, restPin.getLatLng().lng],
        [homePin.getLatLng().lat, homePin.getLatLng().lng]);
      routeLine.setLatLngs([restPin.getLatLng(), homePin.getLatLng()]);
    }
    state.distance_km = Math.max(0.5, state.distance_km);
    $("#distanceLabel").textContent = `${state.distance_km.toFixed(1)} km`;
    $("#distanceWarn").hidden = state.distance_km <= 21;
    render();
  }
  function fillAreas() {
    const c = NG[state.city];
    const opts = c.areas.map((ar, i) => `<option value="${i}">${ar[0]}</option>`).join("");
    $("#fromArea").innerHTML = opts; $("#toArea").innerHTML = opts;
    $("#fromArea").value = state.fromArea; $("#toArea").value = state.toArea;
  }
  function placeRoute() {
    state.pinned = false;
    const c = NG[state.city];
    const [, la1, lo1] = c.areas[state.fromArea];
    let [, la2, lo2] = c.areas[state.toArea];
    if (state.fromArea === state.toArea) { la2 += 0.012; lo2 += 0.012; }   // same area: a short trip down the road
    if (map) {
      restPin.setLatLng([la1, lo1]);
      homePin.setLatLng([la2, lo2]);
      map.fitBounds(L.latLngBounds([restPin.getLatLng(), homePin.getLatLng()]).pad(0.35), { animate: false, maxZoom: 15 });
    } else {
      state.distance_km = haversine([la1, lo1], [la2, lo2]);
    }
    updateDistance();
  }
  function initMap() {
    if (typeof L === "undefined") {
      $(".map-wrap").hidden = true;
      $("#distanceFallback").hidden = false;
      return;
    }
    map = L.map("map", { zoomControl: true, scrollWheelZoom: false, attributionControl: true });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    restPin = L.marker([0, 0], { draggable: true, icon: pinIcon("pin-rest", REST_PATH), title: "Restaurant", keyboard: true }).addTo(map);
    homePin = L.marker([0, 0], { draggable: true, icon: pinIcon("pin-home", HOME_PATH), title: "You", keyboard: true }).addTo(map);
    routeLine = L.polyline([], { color: "#1B1A17", weight: 3, dashArray: "2 8", lineCap: "round", opacity: 0.7 }).addTo(map);
    const onDrag = () => { state.pinned = true; updateDistance(); };
    restPin.on("drag", onDrag);
    homePin.on("drag", onDrag);
  }

  // ---------- Inputs ----------
  function setSliderFill(el) {
    const p = ((el.value - el.min) / (el.max - el.min)) * 100;
    el.style.setProperty("--p", `${p}%`);
  }
  function syncForm() {
    for (const name of ["order_type", "traffic", "weather", "city_type", "vehicle", "vehicle_condition"]) {
      const el = form.querySelector(`input[name=${name}][value="${state[name]}"]`);
      if (el) el.checked = true;
    }
    $("#city").value = state.city;
    $("#hour").value = state.order_hour;
    $("#weekday").value = state.weekday;
    $("#festival").checked = state.festival === "Yes";
    $("#rating").value = state.rider_rating; $("#ratingOut").textContent = state.rider_rating.toFixed(1);
    $("#age").value = state.rider_age; $("#ageOut").textContent = state.rider_age;
    $("#multiOut").textContent = state.multiple_deliveries;
    form.querySelector('[data-step="-1"]').disabled = state.multiple_deliveries <= 0;
    form.querySelector('[data-step="1"]').disabled = state.multiple_deliveries >= 3;
    form.querySelectorAll("input[type=range]").forEach(setSliderFill);
  }
  function bind() {
    $("#city").innerHTML = Object.entries(NG).map(([k, c]) => `<option value="${k}">${c.name}</option>`).join("");
    fillAreas();
    $("#hour").innerHTML = HOURS.map((h) => `<option value="${h}">${fmtHour(h)}</option>`).join("");

    form.addEventListener("change", (e) => {
      const t = e.target;
      if (t.type === "radio") state[t.name] = t.name === "vehicle_condition" ? Number(t.value) : t.value;
      if (t.id === "city") { state.city = t.value; state.fromArea = NG[t.value].from; state.toArea = NG[t.value].to; fillAreas(); placeRoute(); return; }
      if (t.id === "fromArea") { state.fromArea = Number(t.value); placeRoute(); return; }
      if (t.id === "toArea") { state.toArea = Number(t.value); placeRoute(); return; }
      if (t.id === "hour") state.order_hour = Number(t.value);
      if (t.id === "weekday") state.weekday = Number(t.value);
      if (t.id === "festival") state.festival = t.checked ? "Yes" : "No";
      render();
    });
    form.addEventListener("input", (e) => {
      const t = e.target;
      if (t.id === "rating") { state.rider_rating = Number(t.value); $("#ratingOut").textContent = state.rider_rating.toFixed(1); }
      if (t.id === "age") { state.rider_age = Number(t.value); $("#ageOut").textContent = state.rider_age; }
      if (t.id === "distance") { state.distance_km = Number(t.value); $("#distanceOut").textContent = `${t.value} km`; updateDistance(); return; }
      if (t.type === "range") setSliderFill(t);
      render();
    });
    form.querySelectorAll("[data-step]").forEach((b) => b.addEventListener("click", () => {
      state.multiple_deliveries = Math.max(0, Math.min(3, state.multiple_deliveries + Number(b.dataset.step)));
      syncForm(); render();
    }));
    $("#reset").addEventListener("click", () => {
      Object.assign(state, TYPICAL); fillAreas(); syncForm(); placeRoute();
    });
  }

  // ---------- How it works ----------
  function renderHow() {
    const m = meta.metrics;
    const r = Object.fromEntries(m.results.map((x) => [x.model, x]));
    const gbm = r["LightGBM (tuned)"];
    $("#sMae").textContent = gbm.MAE.toFixed(1);
    $("#sR2").textContent = gbm.R2.toFixed(2);
    $("#sCov").textContent = `${Math.round(m.range_coverage * 100)}%`;
    $("#sRows").textContent = (m.train_rows + m.test_rows).toLocaleString("en-US");

    const cmp = [["Guess the average", r["Average time (baseline)"].MAE], ["Linear regression", r["Linear regression (baseline)"].MAE], ["Pronto (LightGBM)", gbm.MAE, true]];
    const maxC = Math.max(...cmp.map((c) => c[1]));
    $("#compareBars").innerHTML = cmp.map(([n, v, hi]) =>
      `<div class="bar ${hi ? "hi" : ""}"><span class="n">${n}</span><span class="t"><span data-w="${(v / maxC) * 100}"></span></span><span class="v">${v.toFixed(2)}</span></div>`).join("");

    const imp = Object.entries(meta.importance).filter(([f]) => NICE_FEATURE[f]).sort((a, b) => b[1] - a[1]).slice(0, 7);
    const maxI = imp[0][1];
    $("#importanceBars").innerHTML = imp.map(([f, v], i) =>
      `<div class="bar ${i === 0 ? "hi" : ""}"><span class="n">${NICE_FEATURE[f]}</span><span class="t"><span data-w="${(v / maxI) * 100}"></span></span><span class="v">${v.toFixed(0)}%</span></div>`).join("");

    const lin = r["Linear regression (baseline)"].MAE;
    $("#compareNote").innerHTML = `Pronto's average error is <b>${Math.round((1 - gbm.MAE / lin) * 100)}% lower</b> than linear regression, and less than half of just guessing the average.`;
    const cov = Math.round(m.range_coverage * 100);
    $("#rangeNote").textContent = `On unseen days, ${cov}% of real delivery times landed inside the model's range.`;

    const grow = () => document.querySelectorAll(".bar .t span").forEach((s) => (s.style.width = `${s.dataset.w}%`));
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { grow(); io.disconnect(); } }, { threshold: 0.2 });
      io.observe($(".how-grid"));
      setTimeout(grow, 2500);
    } else grow();
  }

  // Mobile: show the sticky ETA bar while the tracker card is scrolled away and the form is on screen
  const etaBar = $("#etaBar");
  function updateBar() {
    const t = $("#tracker").getBoundingClientRect();
    const how = $("#how").getBoundingClientRect();
    etaBar.classList.toggle("show", model !== null && t.bottom < 0 && how.top > window.innerHeight * 0.6);
  }
  window.addEventListener("scroll", updateBar, { passive: true });
  window.addEventListener("resize", updateBar);

  // exposed for testing in the browser console
  window.__pronto = { state, predict: (s) => predict(s || state) };

  // ---------- Boot ----------
  bind();
  syncForm();
  initMap();
  Promise.all([fetch("model/model.json").then((r) => r.json()), fetch("model/meta.json").then((r) => r.json())])
    .then(([m, mt]) => {
      model = m; meta = mt;
      placeRoute();
      renderHow();
      render();
    })
    .catch((err) => {
      console.error(err);
      $("#tracker").dataset.state = "error";
      $("#errorBox").hidden = false;
      $("#whyList").innerHTML = "";
    });
})();
