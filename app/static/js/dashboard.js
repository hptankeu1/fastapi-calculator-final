// Uses the stored JWT for an authenticated request to /users/me.
async function loadProfile() {
  if (!Auth.getToken()) {
    window.location.href = "/login";
    return;
  }
  try {
    const res = await authFetch("/users/me");
    if (res.status === 401) {
      Auth.clearSession();
      window.location.href = "/login";
      return;
    }
    const user = await res.json();
    document.getElementById("welcome").textContent = `Welcome, ${user.username}!`;
    document.getElementById("profile-username").textContent = user.username;
    document.getElementById("profile-email").textContent = user.email;
    document.getElementById("profile-created").textContent =
      new Date(user.created_at).toLocaleDateString();
    document.getElementById("profile").hidden = false;
  } catch {
    showMessage("Could not reach the server.", "error");
  }
}

document.getElementById("logout").addEventListener("click", () => {
  Auth.clearSession();
  window.location.href = "/login";
});

loadProfile();
