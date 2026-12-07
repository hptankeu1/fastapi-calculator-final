// Dashboard: profile + calculation BREAD. Every request sends the stored JWT.
const els = {
  rows: document.getElementById("calc-rows"),
  table: document.getElementById("calc-table"),
  empty: document.getElementById("empty-state"),
  count: document.getElementById("calc-count"),
  addForm: document.getElementById("add-form"),
  editPanel: document.getElementById("edit-panel"),
  editForm: document.getElementById("edit-form"),
  readForm: document.getElementById("read-form"),
  details: document.getElementById("calc-details"),
};

function sessionExpired() {
  Auth.clearSession();
  window.location.href = "/login?expired=1";
}

// Runs an API call and turns errors into UI messages. Returns undefined on error.
async function run(action, notFoundText) {
  try {
    return await action();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      sessionExpired();
    } else if (err instanceof ApiError && err.status === 404) {
      showMessage(notFoundText || "Calculation not found.", "error");
    } else if (err instanceof ApiError) {
      showMessage(err.message, "error");
    } else {
      showMessage("Could not reach the server. Please try again.", "error");
    }
    return undefined;
  }
}

// ---------- Profile ----------
async function loadProfile() {
  const res = await authFetch("/users/me");
  if (res.status === 401) { sessionExpired(); return false; }
  const user = await res.json();
  document.getElementById("welcome").textContent = `Welcome, ${user.username}!`;
  document.getElementById("profile-email").textContent = user.email;
  return true;
}

// ---------- Browse ----------
function actionButton(text, className, testId, handler) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = text;
  btn.className = `small ${className}`;
  btn.dataset.testid = testId;
  btn.addEventListener("click", handler);
  return btn;
}

function renderActions(cell, calc) {
  cell.replaceChildren(
    actionButton("View", "secondary view-btn", `view-${calc.id}`, () => showDetails(calc.id)),
    actionButton("Edit", "secondary edit-btn", `edit-${calc.id}`, () => openEdit(calc)),
    actionButton("Delete", "danger-outline delete-btn", `delete-${calc.id}`,
      () => askDelete(cell, calc)),
  );
}

function askDelete(cell, calc) {
  const label = document.createElement("span");
  label.className = "confirm-text";
  label.textContent = `Delete #${calc.id}?`;
  cell.replaceChildren(
    label,
    actionButton("Yes, delete", "danger confirm-delete-btn", `confirm-delete-${calc.id}`,
      () => deleteCalc(calc.id)),
    actionButton("Cancel", "secondary cancel-delete-btn", `cancel-delete-${calc.id}`,
      () => renderActions(cell, calc)),
  );
}

function renderRows(calcs) {
  els.rows.replaceChildren();
  calcs.forEach((calc) => {
    const tr = document.createElement("tr");
    tr.dataset.testid = `calc-row-${calc.id}`;
    tr.dataset.id = calc.id;

    const cells = [
      `#${calc.id}`,
      expression(calc),
      formatNumber(calc.result),
      formatDate(calc.updated_at),
    ];
    const classes = ["col-id", "col-expr", "col-result", "col-date"];
    cells.forEach((text, i) => {
      const td = document.createElement("td");
      td.textContent = text;
      td.className = classes[i];
      tr.appendChild(td);
    });

    const actions = document.createElement("td");
    actions.className = "actions";
    renderActions(actions, calc);
    tr.appendChild(actions);
    els.rows.appendChild(tr);
  });

  els.count.textContent = String(calcs.length);
  els.table.hidden = calcs.length === 0;
  els.empty.hidden = calcs.length !== 0;
}

async function browse() {
  const calcs = await run(() => CalculationsApi.browse());
  if (calcs) renderRows(calcs);
}

// ---------- Add ----------
els.addForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  const { ok, data } = validateCalcForm("add");
  if (!ok) { showMessage("Please fix the errors in the form.", "error"); return; }

  const btn = document.getElementById("add-submit");
  btn.disabled = true;
  const calc = await run(() => CalculationsApi.add(data));
  btn.disabled = false;
  if (!calc) return;

  els.addForm.reset();
  document.getElementById("add-preview").textContent = "";
  showMessage(`Calculation #${calc.id} saved: ${expression(calc)} = ${formatNumber(calc.result)}`,
    "success");
  await browse();
});

// ---------- Read ----------
async function showDetails(id) {
  clearMessage();
  const calc = await run(() => CalculationsApi.read(id), `Calculation #${id} not found.`);
  if (!calc) { els.details.hidden = true; return; }

  const op = OPERATIONS[calc.type];
  document.getElementById("detail-title").textContent =
    `Calculation #${calc.id}: ${expression(calc)} = ${formatNumber(calc.result)}`;
  document.getElementById("detail-id").textContent = calc.id;
  document.getElementById("detail-type").textContent = op ? `${op.label} (${op.symbol})` : calc.type;
  document.getElementById("detail-a").textContent = formatNumber(calc.a);
  document.getElementById("detail-b").textContent = formatNumber(calc.b);
  document.getElementById("detail-result").textContent = formatNumber(calc.result);
  document.getElementById("detail-created").textContent = formatDate(calc.created_at);
  document.getElementById("detail-updated").textContent = formatDate(calc.updated_at);
  els.details.hidden = false;
  els.details.scrollIntoView({ block: "nearest" });
}

els.readForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const input = document.getElementById("read-id");
  const value = input.value.trim();
  if (!/^[1-9]\d*$/.test(value)) {
    setFieldError(input, "Enter a whole number greater than 0.");
    return;
  }
  setFieldError(input, "");
  showDetails(Number(value));
});

document.getElementById("details-close").addEventListener("click", () => {
  els.details.hidden = true;
});

// ---------- Edit ----------
function openEdit(calc) {
  clearMessage();
  clearCalcErrors("edit");
  document.getElementById("edit-id").value = calc.id;
  document.getElementById("edit-title").textContent = `Edit calculation #${calc.id}`;
  document.getElementById("edit-type").value = calc.type;
  document.getElementById("edit-a").value = formatNumber(calc.a);
  document.getElementById("edit-b").value = formatNumber(calc.b);
  document.getElementById("edit-preview").textContent = previewFor("edit");
  els.editPanel.hidden = false;
  els.editPanel.scrollIntoView({ block: "nearest" });
  document.getElementById("edit-a").focus();
}

function closeEdit() {
  els.editPanel.hidden = true;
  els.editForm.reset();
  clearCalcErrors("edit");
}

document.getElementById("edit-cancel").addEventListener("click", closeEdit);

els.editForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  const id = document.getElementById("edit-id").value;
  const { ok, data } = validateCalcForm("edit");
  if (!ok) { showMessage("Please fix the errors in the form.", "error"); return; }

  const btn = document.getElementById("edit-submit");
  btn.disabled = true;
  const calc = await run(() => CalculationsApi.edit(id, data),
    `Calculation #${id} no longer exists.`);
  btn.disabled = false;
  if (!calc) { await browse(); return; }

  closeEdit();
  showMessage(`Calculation #${calc.id} updated: ${expression(calc)} = ${formatNumber(calc.result)}`,
    "success");
  await browse();
  if (!els.details.hidden) showDetails(calc.id);
});

// ---------- Delete ----------
async function deleteCalc(id) {
  clearMessage();
  const result = await run(() => CalculationsApi.remove(id),
    `Calculation #${id} was already deleted.`);
  if (result === null) {
    showMessage(`Calculation #${id} deleted.`, "success");
    if (document.getElementById("edit-id").value === String(id)) closeEdit();
    if (document.getElementById("detail-id").textContent === String(id)) els.details.hidden = true;
  }
  await browse();
}

// ---------- Live previews ----------
["add", "edit"].forEach((prefix) => {
  ["type", "a", "b"].forEach((f) => {
    const el = document.getElementById(`${prefix}-${f}`);
    el.addEventListener(f === "type" ? "change" : "input", () => {
      document.getElementById(`${prefix}-preview`).textContent = previewFor(prefix);
    });
  });
});

// ---------- Misc ----------
document.getElementById("refresh").addEventListener("click", () => { clearMessage(); browse(); });

document.getElementById("logout").addEventListener("click", () => {
  Auth.clearSession();
  window.location.href = "/login";
});

(async function init() {
  if (!Auth.getToken()) { window.location.href = "/login"; return; }
  try {
    if (await loadProfile()) await browse();
  } catch {
    showMessage("Could not reach the server.", "error");
  }
})();
