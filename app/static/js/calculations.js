// Calculation helpers: client-side validation, formatting and the BREAD API calls.
const OPERATIONS = {
  add: { label: "Add", symbol: "+", fn: (a, b) => a + b },
  subtract: { label: "Subtract", symbol: "−", fn: (a, b) => a - b },
  multiply: { label: "Multiply", symbol: "×", fn: (a, b) => a * b },
  divide: { label: "Divide", symbol: "÷", fn: (a, b) => a / b },
};

const NUMBER_RE = /^[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$/;

function parseNumber(raw) {
  const value = String(raw).trim();
  if (!value) return { error: "This field is required." };
  if (!NUMBER_RE.test(value)) return { error: "Enter a valid number." };
  const n = Number(value);
  if (!Number.isFinite(n)) return { error: "Number is too large." };
  return { value: n };
}

// Validates a calculation form. `prefix` is "add" or "edit".
// Returns {ok, data} where data is {type, a, b}.
function validateCalcForm(prefix) {
  const typeEl = document.getElementById(`${prefix}-type`);
  const aEl = document.getElementById(`${prefix}-a`);
  const bEl = document.getElementById(`${prefix}-b`);
  let ok = true;

  const type = typeEl.value;
  if (!Object.prototype.hasOwnProperty.call(OPERATIONS, type)) {
    setFieldError(typeEl, "Choose a valid operation.");
    ok = false;
  } else setFieldError(typeEl, "");

  const a = parseNumber(aEl.value);
  setFieldError(aEl, a.error || "");
  if (a.error) ok = false;

  const b = parseNumber(bEl.value);
  if (b.error) {
    setFieldError(bEl, b.error);
    ok = false;
  } else if (type === "divide" && b.value === 0) {
    setFieldError(bEl, "Cannot divide by zero.");
    ok = false;
  } else setFieldError(bEl, "");

  if (ok && !Number.isFinite(OPERATIONS[type].fn(a.value, b.value))) {
    setFieldError(bEl, "Result is too large.");
    ok = false;
  }

  return { ok, data: ok ? { type, a: a.value, b: b.value } : null };
}

function clearCalcErrors(prefix) {
  ["type", "a", "b"].forEach((f) => setFieldError(document.getElementById(`${prefix}-${f}`), ""));
}

function formatNumber(n) {
  if (!Number.isFinite(n)) return String(n);
  return String(parseFloat(n.toPrecision(12)));
}

function expression(calc) {
  const op = OPERATIONS[calc.type];
  const b = calc.b < 0 ? `(${formatNumber(calc.b)})` : formatNumber(calc.b);
  return `${formatNumber(calc.a)} ${op ? op.symbol : calc.type} ${b}`;
}

function formatDate(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString();
}

// Live preview of the result while the user types (no request sent).
function previewFor(prefix) {
  const type = document.getElementById(`${prefix}-type`).value;
  const a = parseNumber(document.getElementById(`${prefix}-a`).value);
  const b = parseNumber(document.getElementById(`${prefix}-b`).value);
  const op = OPERATIONS[type];
  if (!op || a.error || b.error) return "";
  if (type === "divide" && b.value === 0) return "";
  const result = op.fn(a.value, b.value);
  return Number.isFinite(result) ? `= ${formatNumber(result)}` : "";
}

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function calcRequest(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const res = await authFetch(path, options);
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) {
    throw new ApiError(res.status, formatApiError(data, `Request failed (${res.status}).`));
  }
  return data;
}

const CalculationsApi = {
  browse: () => calcRequest("GET", "/calculations"),
  read: (id) => calcRequest("GET", `/calculations/${id}`),
  add: (data) => calcRequest("POST", "/calculations", data),
  edit: (id, data) => calcRequest("PUT", `/calculations/${id}`, data),
  remove: (id) => calcRequest("DELETE", `/calculations/${id}`),
};
