/*
 * profile.js
 * Loads the logged-in user's profile (GET /api/profile/), fills the form,
 * and saves changes (PUT /api/profile/). Avatar uploads are sent separately
 * as multipart/form-data since our main api() helper always sends JSON.
 */

requireAuth();

async function loadProfile() {
  try {
    const profile = await api("/profile/");
    document.getElementById("profileUsername").textContent = profile.username;
    document.getElementById("profileEmail").textContent = profile.email || "No email set";
    document.getElementById("profileTotalReviews").textContent = profile.total_reviews;
    document.getElementById("profileFavLang").textContent = profile.favorite_language || "None yet";
    document.getElementById("bio").value = profile.bio || "";
    document.getElementById("favoriteLanguage").value = profile.favorite_language || "";
    document.getElementById("darkModePref").checked = !!profile.dark_mode;
    if (profile.avatar) document.getElementById("avatarPreview").src = profile.avatar;
  } catch (err) {
    showToast(err.message || "Could not load profile.", "error");
  }
}

document.getElementById("profileForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("saveProfileBtn");
  const spinner = document.getElementById("saveSpinner");
  btn.disabled = true; spinner.classList.remove("d-none");

  try {
    await api("/profile/", {
      method: "PUT",
      body: JSON.stringify({
        bio: document.getElementById("bio").value,
        favorite_language: document.getElementById("favoriteLanguage").value,
        dark_mode: document.getElementById("darkModePref").checked,
      }),
    });

    const avatarFile = document.getElementById("avatarInput").files[0];
    if (avatarFile) {
      const formData = new FormData();
      formData.append("avatar", avatarFile);
      const res = await fetch(`${API_BASE}/profile/`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${getAccessToken()}` },
        body: formData,
      });
      if (!res.ok) throw new Error("Avatar upload failed.");
    }

    // Apply the saved theme preference immediately.
    const theme = document.getElementById("darkModePref").checked ? "dark" : "light";
    localStorage.setItem("theme", theme);
    applyTheme(theme);

    showToast("Profile updated successfully!", "success");
    loadProfile();
  } catch (err) {
    showToast(err.message || "Could not save profile.", "error");
  } finally {
    btn.disabled = false; spinner.classList.add("d-none");
  }
});

document.addEventListener("DOMContentLoaded", loadProfile);
