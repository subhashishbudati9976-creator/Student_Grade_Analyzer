"use strict";

const byId = id => document.getElementById(id);
const form = byId("editor");
const rows = byId("rows");
const result = byId("result");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let timer;
let activeRequest;

function subjectIcon(name) {
  if (/math|algebra|geometry|statistic/i.test(name)) return "math";
  if (/english|literature|language|hindi/i.test(name)) return "book";
  if (/computer|programming|coding|informatics/i.test(name)) return "code";
  if (/science|physics|biology|chemistry/i.test(name)) return "flask";
  if (/history|social|geography|economics|civics/i.test(name)) return "globe";
  return "other";
}

function labelRows() {
  Array.from(rows.children).forEach((row, index) => {
    const [name, mark] = row.querySelectorAll("input");
    const subject = name.value || "subject " + (index + 1);
    name.setAttribute("aria-label", "Subject " + (index + 1));
    mark.setAttribute("aria-label", "Marks for " + subject);
    row.querySelector("button").setAttribute("aria-label", "Remove " + subject);
    const tile = row.querySelector(".tile");
    const icon = subjectIcon(name.value);
    tile.className = "tile " + icon;
    tile.querySelector("use").setAttribute("href", "#i-" + icon);
    row.querySelectorAll(".error").forEach((field, i) => {
      const input = [name, mark][i];
      field.id = input.name + "-" + index;
      input.setAttribute("aria-describedby", field.id);
    });
  });
}

function showReport(data) {
  const bars = Array.from(result.querySelectorAll(".fill"), bar => bar.style.width);
  const previous = byId("grade")?.textContent;
  result.innerHTML = data.html;
  form.querySelectorAll(".error").forEach(node => {
    node.textContent = data.errors[node.id] || "";
  });
  form.querySelectorAll("[aria-describedby]").forEach(input => {
    const field = input.getAttribute("aria-describedby");
    input.setAttribute("aria-invalid", data.errors[field] ? "true" : "false");
  });
  const stamp = byId("status");
  byId("save").disabled = byId("print").disabled = !stamp;
  if (!stamp || reducedMotion.matches) return;
  if (previous !== byId("grade").textContent) {
    stamp.animate([{transform: "rotate(-9deg) scale(1.14)"}, {transform: "rotate(-5deg)"}],
                  {duration: 180, easing: "ease-out"});
  }
  result.querySelectorAll(".fill").forEach((bar, i) => {
    bar.animate([{width: bars[i] || "0%"}, {width: bar.style.width}], 220);
  });
}

function refresh() {
  labelRows();
  byId("save").disabled = byId("print").disabled = true;
  // A slow response for an earlier keystroke must not replace newer marks.
  clearTimeout(timer);
  activeRequest?.abort();
  timer = setTimeout(async () => {
    activeRequest = new AbortController();
    try {
      const response = await fetch("/preview", {
        method: "POST", body: new FormData(form), signal: activeRequest.signal
      });
      if (!response.ok) throw new Error();
      showReport(await response.json());
    } catch (error) {
      if (error.name !== "AbortError") {
        result.textContent = "Could not load the report. Check that Flask is running, then edit a field to retry.";
      }
    }
  }, 120);
}

if (form) {
  labelRows();
  form.addEventListener("input", refresh);
  byId("add").onclick = () => {
    rows.append(byId("blank").content.cloneNode(true));
    refresh();
    rows.lastElementChild.querySelector("input").focus();
  };
  rows.onclick = event => {
    const button = event.target.closest(".remove");
    if (!button) return;
    const row = button.closest(".entry");
    const neighbour = row.nextElementSibling || row.previousElementSibling;
    row.remove();
    refresh();
    (neighbour?.querySelector("input") || byId("add")).focus();
  };
  byId("print").onclick = () => window.print();
}

document.querySelectorAll("form[data-confirm]").forEach(action => {
  action.onsubmit = () => window.confirm(action.dataset.confirm);
});
const scalePanel = byId("scale");
const scaleForm = byId("scaleForm");
byId("rules").onclick = () => {
  scaleForm.reset();
  byId("scaleError").textContent = "";
  scalePanel.showModal();
};
byId("closeScale").onclick = () => scalePanel.close();
scaleForm.onsubmit = async event => {
  event.preventDefault();
  const data = new FormData(scaleForm);
  data.set("action", event.submitter?.value || "save");
  try {
    const response = await fetch("/scale", {method: "POST", body: data});
    const saved = await response.json();
    if (!response.ok) {
      byId("scaleError").textContent = saved.error;
      return;
    }
    for (const [letter, minimum] of Object.entries(saved.scale)) {
      scaleForm.elements.namedItem(letter).defaultValue = minimum;
    }
    scalePanel.close();
    if (form) refresh();
    else if (location.pathname !== "/import") location.reload();
  } catch {
    byId("scaleError").textContent = "Could not save the scale. Check the connection and retry.";
  }
};
