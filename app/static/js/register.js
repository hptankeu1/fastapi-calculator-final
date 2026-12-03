const form = document.getElementById("register-form");
const emailInput = document.getElementById("email");
const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password");
const confirmInput = document.getElementById("confirm-password");
const submitBtn = document.getElementById("submit");

function validate() {
  let ok = true;
  const email = emailInput.value.trim();
  const username = usernameInput.value.trim();
  const password = passwordInput.value;

  if (!email) { setFieldError(emailInput, "Email is required."); ok = false; }
  else if (!isValidEmail(email)) { setFieldError(emailInput, "Enter a valid email address."); ok = false; }
  else setFieldError(emailInput, "");

  if (username && !/^[A-Za-z0-9_]{3,50}$/.test(username)) {
    setFieldError(usernameInput, "Username must be 3–50 letters, numbers or underscores.");
    ok = false;
  } else setFieldError(usernameInput, "");

  const pwErr = passwordError(password);
  setFieldError(passwordInput, pwErr);
  if (pwErr) ok = false;

  if (confirmInput.value !== password) {
    setFieldError(confirmInput, "Passwords do not match.");
    ok = false;
  } else setFieldError(confirmInput, "");

  return ok;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();

  if (!validate()) {
    showMessage("Please fix the errors below.", "error");
    return;
  }

  const body = { email: emailInput.value.trim(), password: passwordInput.value };
  const username = usernameInput.value.trim();
  if (username) body.username = username;

  submitBtn.disabled = true;
  try {
    const { ok, status, data } = await apiPost("/register", body);
    if (ok) {
      Auth.saveSession(data.access_token, data.user);
      showMessage(`Registration successful! Welcome, ${data.user.username}. Redirecting…`, "success");
      form.reset();
      setTimeout(() => { window.location.href = "/dashboard"; }, 1500);
    } else if (status === 409) {
      showMessage("An account with that email or username already exists.", "error");
    } else {
      showMessage(formatApiError(data, "Registration failed. Please try again."), "error");
    }
  } catch {
    showMessage("Could not reach the server. Please try again.", "error");
  } finally {
    submitBtn.disabled = false;
  }
});
