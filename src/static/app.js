document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupContainer = document.getElementById("signup-container");
  const messageDiv = document.getElementById("message");
  const userMenuToggle = document.getElementById("user-menu-toggle");
  const userMenu = document.getElementById("user-menu");
  const openLoginButton = document.getElementById("open-login");
  const logoutButton = document.getElementById("logout-button");
  const teacherIdentity = document.getElementById("teacher-identity");
  const loginDialog = document.getElementById("login-dialog");
  const loginForm = document.getElementById("login-form");
  const loginError = document.getElementById("login-error");
  let teacherAuthenticated = false;

  function showMessage(message, type) {
    messageDiv.textContent = message;
    messageDiv.className = type;
    messageDiv.classList.remove("hidden");

    setTimeout(() => {
      messageDiv.classList.add("hidden");
    }, 5000);
  }

  function updateTeacherUI(username) {
    teacherAuthenticated = Boolean(username);
    signupContainer.hidden = !teacherAuthenticated;
    openLoginButton.hidden = teacherAuthenticated;
    teacherIdentity.hidden = !teacherAuthenticated;
    logoutButton.hidden = !teacherAuthenticated;
    teacherIdentity.textContent = teacherAuthenticated
      ? `Signed in as ${username}`
      : "";
  }

  async function refreshAuthStatus() {
    const response = await fetch("/auth/status");
    if (!response.ok) {
      throw new Error("Unable to check teacher login status");
    }

    const status = await response.json();
    updateTeacherUI(status.authenticated ? status.username : null);
  }

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) {
        throw new Error("Unable to load activities");
      }
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;

        activityCard.innerHTML = `
          <h4></h4>
          <p class="activity-description"></p>
          <p><strong>Schedule:</strong> <span class="activity-schedule"></span></p>
          <p><strong>Availability:</strong> <span class="activity-availability"></span></p>
          <div class="participants-container"></div>
        `;
        activityCard.querySelector("h4").textContent = name;
        activityCard.querySelector(".activity-description").textContent =
          details.description;
        activityCard.querySelector(".activity-schedule").textContent =
          details.schedule;
        activityCard.querySelector(".activity-availability").textContent =
          `${spotsLeft} spots left`;

        const participantsContainer = activityCard.querySelector(
          ".participants-container"
        );
        if (details.participants.length > 0) {
          const participantsHeading = document.createElement("h5");
          participantsHeading.textContent = "Participants:";
          participantsContainer.appendChild(participantsHeading);

          const participantsList = document.createElement("ul");
          participantsList.className = "participants-list";
          details.participants.forEach((email) => {
            const listItem = document.createElement("li");
            const emailSpan = document.createElement("span");
            emailSpan.className = "participant-email";
            emailSpan.textContent = email;
            listItem.appendChild(emailSpan);

            if (teacherAuthenticated) {
              const removeButton = document.createElement("button");
              removeButton.className = "delete-btn";
              removeButton.textContent = "Unregister";
              removeButton.setAttribute(
                "aria-label",
                `Unregister ${email} from ${name}`
              );
              removeButton.dataset.activity = name;
              removeButton.dataset.email = email;
              removeButton.addEventListener("click", handleUnregister);
              listItem.appendChild(removeButton);
            }

            participantsList.appendChild(listItem);
          });
          participantsContainer.appendChild(participantsList);
        } else {
          const emptyMessage = document.createElement("p");
          const emphasis = document.createElement("em");
          emphasis.textContent = "No participants yet";
          emptyMessage.appendChild(emphasis);
          participantsContainer.appendChild(emptyMessage);
        }

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.currentTarget;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage(result.message, "success");
        await fetchActivities();
      } else {
        if (response.status === 401) {
          await refreshAuthStatus();
          showMessage("Teacher session expired. Please log in again.", "error");
        } else {
          showMessage(result.detail || "An error occurred", "error");
        }
      }
    } catch (error) {
      showMessage("Failed to unregister. Please try again.", "error");
      console.error("Error unregistering:", error);
    }
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginError.textContent = "";
    loginError.classList.add("hidden");

    const formData = new FormData(loginForm);
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: formData.get("username"),
          password: formData.get("password"),
        }),
      });
      const result = await response.json();

      if (!response.ok) {
        loginError.textContent = result.detail || "Unable to log in.";
        loginError.classList.remove("hidden");
        return;
      }

      loginDialog.close();
      loginForm.reset();
      userMenu.hidden = true;
      userMenuToggle.setAttribute("aria-expanded", "false");
      await refreshAuthStatus();
      await fetchActivities();
      showMessage("Logged in as a teacher.", "success");
    } catch (error) {
      loginError.textContent = "Unable to log in. Please try again.";
      loginError.classList.remove("hidden");
      console.error("Error logging in:", error);
    }
  });

  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/auth/logout", { method: "POST" });
      if (!response.ok) {
        throw new Error("Unable to log out");
      }
      updateTeacherUI(null);
      userMenu.hidden = true;
      userMenuToggle.setAttribute("aria-expanded", "false");
      await fetchActivities();
      showMessage("Logged out.", "success");
    } catch (error) {
      showMessage("Unable to log out. Please try again.", "error");
      console.error("Error logging out:", error);
    }
  });

  userMenuToggle.addEventListener("click", () => {
    userMenu.hidden = !userMenu.hidden;
    userMenuToggle.setAttribute("aria-expanded", String(!userMenu.hidden));
  });

  openLoginButton.addEventListener("click", () => {
    userMenu.hidden = true;
    userMenuToggle.setAttribute("aria-expanded", "false");
    loginError.textContent = "";
    loginError.classList.add("hidden");
    loginDialog.showModal();
  });

  document.getElementById("close-login").addEventListener("click", () => {
    loginDialog.close();
  });

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = document.getElementById("activity").value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage(result.message, "success");
        signupForm.reset();
        await fetchActivities();
      } else {
        if (response.status === 401) {
          await refreshAuthStatus();
          showMessage("Teacher session expired. Please log in again.", "error");
        } else {
          showMessage(result.detail || "An error occurred", "error");
        }
      }
    } catch (error) {
      showMessage("Failed to sign up. Please try again.", "error");
      console.error("Error signing up:", error);
    }
  });

  // Initialize app
  refreshAuthStatus()
    .catch((error) => {
      console.error("Error checking teacher login status:", error);
      updateTeacherUI(null);
    })
    .finally(fetchActivities);
});
