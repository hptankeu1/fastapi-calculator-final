const form = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const submitBtn = document.getElementById("submit");

const params = new URLSearchParams(window.location.search);
if (params.has("expired")) {
  showMessage("Your session has expired. Please log in again.", "error");
} else if (params.has("password_changed")) {
  showMessage("Password updated. Log in with your new password.", "success");
}

function validate() {
  let ok = true;
  const email = emailInput.value.trim();

  if (!email) { setFieldError(emailInput, "Email is required."); ok = false; }
  else if (!isValidEmail(email)) { setFieldError(emailInput, "Enter a valid email address."); ok = false; }
  else setFieldError(emailInput, "");

  if (!passwordInput.value) { setFieldError(passwordInput, "Password is required."); ok = false; }
  else setFieldError(passwordInput, "");

  return ok;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  if (!validate()) return;

  submitBtn.disabled = true;
  try {
    const { ok, status, data } = await apiPost("/login", {
      email: emailInput.value.trim(),
      password: passwordInput.value,
    });
    if (ok) {
      Auth.saveSession(data.access_token, data.user);
      showMessage(`Login successful! Welcome back, ${data.user.username}. Redirecting…`, "success");
      setTimeout(() => { window.location.href = "/dashboard"; }, 1500);
    } else if (status === 401) {
      Auth.clearSession();
      showMessage("Invalid email or password.", "error");
    } else {
      showMessage(formatApiError(data, "Login failed. Please try again."), "error");
    }
  } catch {
    showMessage("Could not reach the server. Please try again.", "error");
  } finally {
    submitBtn.disabled = false;
  }
});
