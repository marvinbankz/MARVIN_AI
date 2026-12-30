const chat = document.querySelector("#chat");
const form = document.querySelector("#chatForm");
const messageInput = document.querySelector("#message");
const status = document.querySelector("#status");
const recent = document.querySelector("#recent");
const profileDialog = document.querySelector("#profileDialog");
const settingsDialog = document.querySelector("#settingsDialog");
const authPanel = document.querySelector("#authPanel");
const authForm = document.querySelector("#authForm");
const authMessage = document.querySelector("#authMessage");
const authSubmit = document.querySelector("#authSubmit");
const authToggle = document.querySelector("#authToggle");
let supabaseClient;
let session;
let authMode = "signin";

async function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (session) headers.set("Authorization", `Bearer ${session.access_token}`);
  return fetch(url, {...options, headers});
}

function addMessage(role, content) {
  const item = document.createElement("article");
  item.className = `message ${role}`;
  const label = document.createElement("span");
  label.className = "role";
  label.textContent = role === "user" ? "YOU" : "MARVIN AI";
  item.append(label, document.createTextNode(content));
  chat.append(item);
  chat.scrollTop = chat.scrollHeight;
}

async function loadConversation() {
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const response = await apiFetch("/api/conversations");
  if (!response.ok || session?.access_token !== activeToken) return;
  const messages = await response.json();
  if (session?.access_token !== activeToken) return;
  chat.replaceChildren();
  if (!messages.length) {
    addMessage("assistant", "Hello. How can I help?");
  } else {
    messages.forEach((message) => {
      if (message.role === "user" || message.role === "assistant") {
        addMessage(message.role, message.content);
      }
    });
  }
  loadRecent();
}

async function loadRecent() {
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const response = await apiFetch("/api/conversations");
  if (!response.ok || session?.access_token !== activeToken) return;
  const messages = await response.json();
  if (session?.access_token !== activeToken) return;
  const titles = [];
  for (const message of [...messages].reverse()) {
    if (message.role !== "user" || titles.includes(message.content)) continue;
    titles.push(message.content);
    if (titles.length === 6) break;
  }
  recent.replaceChildren();
  if (!titles.length) {
    const empty = document.createElement("button");
    empty.textContent = "No recent conversations";
    empty.disabled = true;
    recent.append(empty);
    return;
  }
  titles.forEach((title) => {
    const button = document.createElement("button");
    button.textContent = title.length > 34 ? `${title.slice(0, 31)}...` : title;
    button.addEventListener("click", () => {
      document.querySelectorAll(".message").forEach((item) => item.hidden = !item.textContent.includes(title));
    });
    recent.append(button);
  });
}

async function refreshStatus() {
  const response = await fetch("/api/status");
  const data = await response.json();
  const text = data.ai === "gemini" ? `Gemini · ${data.model}` : "Demo mode";
  status.textContent = text;
  document.querySelector("#settingsStatus").textContent =
    data.ai === "gemini"
      ? `Connected to Gemini (${data.model}).`
      : "Demo mode is active. Configure GEMINI_API_KEY on the server.";
}

async function loadProfile() {
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const response = await apiFetch("/api/profile");
  if (!response.ok || session?.access_token !== activeToken) return;
  const profile = await response.json();
  if (session?.access_token !== activeToken) return;
  document.querySelector("#profileName").textContent =
    profile.name || "Personal profile";
  document.querySelector("#avatar").textContent =
    profile.name ? profile.name.trim()[0].toUpperCase() : "M";
}

function showAuthenticatedApp(authSession) {
  session = authSession;
  authPanel.hidden = Boolean(session);
  document.querySelector("#sidebar").hidden = !session;
  document.querySelector("#main").hidden = !session;
  if (session) {
    loadConversation();
    loadProfile();
    refreshStatus();
  } else {
    chat.replaceChildren();
    recent.replaceChildren();
    document.querySelector("#profileName").textContent = "Personal profile";
    document.querySelector("#avatar").textContent = "M";
    document.querySelector("#profileNameInput").value = "";
    document.querySelector("#sportInput").value = "";
    profileDialog.close();
    settingsDialog.close();
  }
}

authToggle.addEventListener("click", () => {
  authMode = authMode === "signin" ? "signup" : "signin";
  authSubmit.textContent = authMode === "signin" ? "Sign in" : "Create account";
  authToggle.textContent = authMode === "signin"
    ? "Create an account"
    : "Already have an account? Sign in";
  document.querySelector("#authPassword").autocomplete =
    authMode === "signin" ? "current-password" : "new-password";
  authMessage.textContent = authMode === "signin"
    ? "Sign in to continue."
    : "Create an account to keep your chats private.";
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!supabaseClient) {
    authMessage.textContent = "Sign-in is not configured yet.";
    return;
  }

  authSubmit.disabled = true;
  authMessage.textContent = "Please wait...";
  const credentials = {
    email: document.querySelector("#authEmail").value.trim(),
    password: document.querySelector("#authPassword").value,
  };
  let result;
  try {
    result = authMode === "signin"
      ? await supabaseClient.auth.signInWithPassword(credentials)
      : await supabaseClient.auth.signUp(credentials);
  } catch (error) {
    authSubmit.disabled = false;
    authMessage.textContent = "Could not contact the sign-in service. Try again.";
    return;
  }
  authSubmit.disabled = false;

  if (result.error) {
    authMessage.textContent = result.error.message;
    return;
  }
  if (result.data.session) {
    showAuthenticatedApp(result.data.session);
  } else {
    authMessage.textContent =
      "Check your email for a verification link, then sign in.";
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const message = messageInput.value.trim();
  if (!message) return;
  messageInput.value = "";
  addMessage("user", message);
  const response = await apiFetch("/api/chat", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({message}),
  });
  if (session?.access_token !== activeToken) return;
  const data = await response.json();
  if (!response.ok) {
    addMessage("assistant", data.detail || "Could not reach MARVIN.");
  } else {
    addMessage("assistant", data.reply);
  }
  loadRecent();
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelector("#newChat").addEventListener("click", async () => {
  await apiFetch("/api/conversations/clear", {method: "POST"});
  loadConversation();
});

document.querySelector("#openProfile").addEventListener("click", async () => {
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const response = await apiFetch("/api/profile");
  if (!response.ok || session?.access_token !== activeToken) return;
  const profile = await response.json();
  if (session?.access_token !== activeToken) return;
  document.querySelector("#profileNameInput").value = profile.name;
  document.querySelector("#sportInput").value = profile.favorite_sport;
  profileDialog.showModal();
});

document.querySelector("#closeProfile").addEventListener("click", () => profileDialog.close());
document.querySelector("#profileForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const activeToken = session?.access_token;
  if (!activeToken) return;
  const name = document.querySelector("#profileNameInput").value;
  const favorite_sport = document.querySelector("#sportInput").value;
  const response = await apiFetch("/api/profile", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({name, favorite_sport}),
  });
  if (!response.ok || session?.access_token !== activeToken) return;
  document.querySelector("#profileName").textContent = name || "Personal profile";
  document.querySelector("#avatar").textContent = name.trim() ? name.trim()[0].toUpperCase() : "M";
  profileDialog.close();
});

document.querySelector("#signOut").addEventListener("click", async () => {
  const {error} = await supabaseClient.auth.signOut();
  if (error) {
    authMessage.textContent = error.message;
    return;
  }
  showAuthenticatedApp(null);
});

document.querySelector("#openSettings").addEventListener("click", () => settingsDialog.showModal());
document.querySelector("#closeSettings").addEventListener("click", () => settingsDialog.close());
document.querySelector("#themeSelect").addEventListener("change", (event) => {
  document.body.classList.toggle("light", event.target.value === "light");
  localStorage.setItem("marvin-theme", event.target.value);
});

const savedTheme = localStorage.getItem("marvin-theme");
if (savedTheme) {
  document.querySelector("#themeSelect").value = savedTheme;
  document.body.classList.toggle("light", savedTheme === "light");
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

async function initializeAuth() {
  let config;
  try {
    const response = await fetch("/api/auth/config");
    if (!response.ok) throw new Error("Authentication settings are unavailable.");
    config = await response.json();
  } catch (error) {
    authMessage.textContent = "Could not load sign-in settings. Try again later.";
    authSubmit.disabled = true;
    authToggle.disabled = true;
    return;
  }
  if (!config.url || !config.anonKey || !window.supabase) {
    authMessage.textContent =
      "Sign-in is not configured. Ask the site owner to finish setup.";
    authSubmit.disabled = true;
    authToggle.disabled = true;
    return;
  }
  supabaseClient = window.supabase.createClient(config.url, config.anonKey);
  const {data, error} = await supabaseClient.auth.getSession();
  if (error) {
    authMessage.textContent = error.message;
    return;
  }
  showAuthenticatedApp(data.session);
  supabaseClient.auth.onAuthStateChange((_event, nextSession) => {
    showAuthenticatedApp(nextSession);
  });
}

initializeAuth();
