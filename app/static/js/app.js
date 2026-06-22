document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector("[data-menu-toggle]");
  if (toggle) toggle.addEventListener("click", () => document.querySelector("#main-nav").classList.toggle("open"));
  document.querySelectorAll("form[data-confirm]").forEach(f => f.addEventListener("submit", e => {
    if (!confirm(f.dataset.confirm || "آیا مطمئن هستید؟")) e.preventDefault();
  }));
  const chartEl = document.querySelector("#revenueChart");
  if (chartEl && window.Chart) fetch(chartEl.dataset.url).then(r => r.json()).then(data => {
    new Chart(chartEl, {type:"line", data:{labels:data.labels,datasets:[{label:"عواید (افغانی)",data:data.values,borderColor:"#0f766e",backgroundColor:"rgba(20,184,166,.12)",fill:true,tension:.35}]}, options:{responsive:true,plugins:{legend:{display:true}}}});
  }).catch(()=>{});
});
