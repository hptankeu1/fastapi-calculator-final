// Profile page: update username/email and change password. Uses the stored JWT.
const profileForm = document.getElementById("profile-form");
const usernameInput = document.getElementById("username");
const emailInput = document.getElementById("email");
const passwordForm = document.getElementById("password-form");
const currentInput = document.getElementById("current-password");
const newInput = document.getElementById("new-password");
const confirmInput = document.getElementById("confirm-new-password");

let currentUser = null;

function sessionExpired() {
  Auth.clearSession();
  window.location.href = "/login?expired=1";
}

async function sendJson(method, path, body) {
  const res = await authFetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  return { ok: res.ok, status: res.status, data };
}

function fillProfile(user) {
  currentUser = user;
  usernameInput.value = user.username;
  emailInput.value = user.email;
  document.getElementById("member-since").textContent =
    `Member since ${new Date(user.created_at).toLocaleDateString()}`;
}

async function loadProfile() {
  if (!Auth.getToken()) { window.location.href = "/login"; return; }
  try {
    const res = await authFetch("/users/me");
    if (res.status === 401) { sessionExpired(); return; }
    fillProfile(await res.json());
  } catch {
    showMessage("Could not reach the server.", "error");
  }
}

// ---------- Profile details ----------
function validateProfile() {
  let ok = true;
  const username = usernameInput.value.trim();
  const email = emailInput.value.trim();

  if (!/^[A-Za-z0-9_]{3,50}$/.test(username)) {
    setFieldError(usernameInput, "Username must be 3–50 letters, numbers or underscores.");
    ok = false;
  } else setFieldError(usernameInput, "");

  if (!isValidEmail(email)) {
    setFieldError(emailInput, "Enter a valid email address.");
    ok = false;
  } else setFieldError(emailInput, "");

  return ok;
}

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  if (!validateProfile()) return;

  const body = {};
  const username = usernameInput.value.trim();
  const email = emailInput.value.trim().toLowerCase();
  if (username !== currentUser.username) body.username = username;
  if (email !== currentUser.email) body.email = email;
  if (Object.keys(body).length === 0) {
    showMessage("Nothing to update: your details are unchanged.", "info");
    return;
  }

  const btn = document.getElementById("save-profile");
  btn.disabled = true;
  try {
    const { ok, status, data } = await sendJson("PUT", "/users/me", body);
    if (ok) {
      fillProfile(data);
      Auth.saveSession(Auth.getToken(), data);
      showMessage("Profile updated successfully.", "success");
    } else if (status === 401) {
      sessionExpired();
    } else {
      showMessage(formatApiError(data, "Could not update your profile."), "error");
    }
  } catch {
    showMessage("Could not reach the server. Please try again.", "error");
  } finally {
    btn.disabled = false;
  }
});

// ---------- Password change ----------
function validatePassword() {
  let ok = true;
  if (!currentInput.value) {
    setFieldError(currentInput, "Enter your current password.");
    ok = false;
  } else setFieldError(currentInput, "");

  let newErr = passwordError(newInput.value);
  if (!newErr && newInput.value === currentInput.value) {
    newErr = "New password must be different from the current password.";
  }
  setFieldError(newInput, newErr);
  if (newErr) ok = false;

  if (confirmInput.value !== newInput.value) {
    setFieldError(confirmInput, "Passwords do not match.");
    ok = false;
  } else setFieldError(confirmInput, "");

  return ok;
}

passwordForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  if (!validatePassword()) return;

  const btn = document.getElementById("change-password");
  btn.disabled = true;
  try {
    const { ok, status, data } = await sendJson("POST", "/users/me/change-password", {
      current_password: currentInput.value,
      new_password: newInput.value,
      confirm_new_password: confirmInput.value,
    });
    if (ok) {
      passwordForm.reset();
      showMessage("Password changed successfully. Please log in again.", "success");
      Auth.clearSession();
      setTimeout(() => { window.location.href = "/login?password_changed=1"; }, 1500);
    } else if (status === 400) {
      setFieldError(currentInput, "Current password is incorrect.");
      showMessage(formatApiError(data, "Current password is incorrect."), "error");
    } else if (status === 401) {
      sessionExpired();
    } else {
      showMessage(formatApiError(data, "Could not change your password."), "error");
    }
  } catch {
    showMessage("Could not reach the server. Please try again.", "error");
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("logout").addEventListener("click", () => {
  Auth.clearSession();
  window.location.href = "/login";
});

loadProfile();
