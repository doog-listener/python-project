/*
 * auth.js
 * Handles the Login and Signup forms. Both forms call the API, store the
 * returned JWT tokens in localStorage, and redirect to the dashboard.
 */

document.getElementById("loginForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("loginBtn");
  const spinner = document.getElementById("loginSpinner");
  btn.disabled = true; spinner.classList.remove("d-none");

  try {
    const data = await api("/login/", {
      method: "POST",
      body: JSON.stringify({
        username: document.getElementById("username").value.trim(),
        password: document.getElementById("password").value,
      }),
    });
    setTokens({ access: data.access, refresh: data.refresh });
    showToast("Login successful! Redirecting...", "success");
    setTimeout(() => (window.location.href = "/dashboard/"), 500);
  } catch (err) {
    showToast(err.message || "Login failed. Check your credentials.", "error");
  } finally {
    btn.disabled = false; spinner.classList.add("d-none");
  }
});

document.getElementById("signupForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("signupBtn");
  const spinner = document.getElementById("signupSpinner");

  const password = document.getElementById("password").value;
  const password2 = document.getElementById("password2").value;
  if (password !== password2) {
    showToast("Passwords do not match.", "error");
    return;
  }

  btn.disabled = true; spinner.classList.remove("d-none");
  try {
    const data = await api("/signup/", {
      method: "POST",
      body: JSON.stringify({
        username: document.getElementById("username").value.trim(),
        email: document.getElementById("email").value.trim(),
        password,
        password2,
      }),
    });
    setTokens({ access: data.tokens.access, refresh: data.tokens.refresh });
    showToast("Account created! Redirecting...", "success");
    setTimeout(() => (window.location.href = "/dashboard/"), 500);
  } catch (err) {
    showToast(err.message || "Signup failed. Please check your details.", "error");
  } finally {
    btn.disabled = false; spinner.classList.add("d-none");
  }
});
