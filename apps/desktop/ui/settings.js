// The Settings / Server Details window. This window shows only bundled
// pages and is the only one granted app commands; every value is validated
// again in Rust before it is saved.
"use strict";

const invoke = (cmd, args) => window.__TAURI_INTERNALS__.invoke(cmd, args);
const $ = (id) => document.getElementById(id);
const form = $("settings-form");

const SOURCES = {
  file: "Using the saved configuration.",
  environment:
    "Using the developer LRH_CONSOLE_* environment settings for this session.",
  none: "No configuration yet. Choose a program and workspace, then Save.",
};

// What the form holds, and what Save does, under a developer override.
function overrideWarning(view) {
  const values = view.config
    ? "The values below come from your saved configuration file."
    : view.saved_problem
      ? "Your saved configuration file cannot be read, so it is not shown below. " +
        "Save replaces it."
      : "There is no saved configuration file yet.";
  const unapplied = view.config
    ? " A session started under an override does not apply your saved browser " +
      "choice and appearance until you Save."
    : "";
  return (
    `${values} The LRH_CONSOLE_* settings still control this session's program ` +
    "and workspace. Save updates the saved file, which a later session uses " +
    "when started without those variables; the browser choice and appearance " +
    `also apply immediately.${unapplied}`
  );
}

function kind() {
  return form.querySelector('input[name="kind"]:checked').value;
}

function showKind() {
  for (const section of form.querySelectorAll("[data-kind]")) {
    section.hidden = section.dataset.kind !== kind();
  }
}

function clearErrors() {
  for (const element of form.querySelectorAll(".field-error")) {
    element.textContent = "";
  }
}

function fill(config) {
  if (!config) return;
  const launch = config.launch;
  form.querySelector(`input[name="kind"][value="${launch.kind}"]`).checked = true;
  $("path").value = launch.kind === "executable" ? launch.path : "";
  $("interpreter").value = launch.kind === "python" ? launch.interpreter : "";
  $("pythonpath").value = (launch.kind === "python" && launch.pythonpath) || "";
  $("workspace").value = config.workspace;
  $("browser").value = config.browser;
  $("start_on_open").checked = config.start_on_open;
  form.querySelector(
    `input[name="appearance"][value="${config.appearance || "system"}"]`,
  ).checked = true;
  showKind();
}

function collect() {
  const launch =
    kind() === "executable"
      ? { kind: "executable", path: $("path").value.trim() }
      : {
          kind: "python",
          interpreter: $("interpreter").value.trim(),
          pythonpath: $("pythonpath").value.trim() || null,
        };
  return {
    launch,
    workspace: $("workspace").value.trim(),
    browser: $("browser").value,
    start_on_open: $("start_on_open").checked,
    appearance: form.querySelector('input[name="appearance"]:checked').value,
  };
}

async function loadSettings() {
  const view = await invoke("get_settings");
  $("source").textContent =
    (view.bad_profile
      ? "Nothing was read, and nothing can be saved."
      : SOURCES[view.source] || "") +
    (view.config_path ? ` Configuration file: ${view.config_path}` : "");
  $("problem").hidden = !view.problem;
  $("problem").textContent =
    view.problem && view.source === "environment"
      ? `${view.problem}. Saving here cannot fix this: correct or unset the ` +
        "LRH_CONSOLE_* variables, then reopen LRH Console."
      : view.problem || "";
  const overridden = view.source === "environment";
  $("override-warning").hidden = !overridden;
  $("override-warning-detail").textContent = overridden ? overrideWarning(view) : "";
  $("saved-problem").hidden = !view.saved_problem;
  $("saved-problem-detail").textContent = view.saved_problem || "";
  fill(view.config);
}

function addDetail(list, name, value) {
  const term = document.createElement("dt");
  term.textContent = name;
  const description = document.createElement("dd");
  description.textContent = value === null || value === undefined || value === "" ? "—" : String(value);
  list.append(term, description);
}

async function loadDetails() {
  const details = await invoke("get_server_details");
  const list = $("details");
  list.replaceChildren();
  addDetail(list, "State", details.state);
  addDetail(list, "Owned process", details.owned_pid ? `pid ${details.owned_pid} (started by this app)` : null);
  addDetail(list, "Endpoint", details.endpoint);
  addDetail(list, "Configured workspace", details.configured_workspace);
  const served = details.served_workspace && details.served_workspace.project_root;
  addDetail(
    list,
    "Served workspace",
    served && details.same_workspace && served !== details.configured_workspace
      ? `${served} (the same directory as the configured workspace)`
      : served,
  );
  addDetail(list, "Protocol version", details.protocol_version);
  addDetail(list, "Server", details.backend && `${details.backend.name || "lrh"} ${details.backend.version || ""} (Python ${details.backend.python || "?"})`);
  addDetail(list, "Last error", details.last_error_code && `${details.last_error_code}: ${details.last_error_message || ""}`);
  addDetail(list, "Last exit code", details.last_exit_code);
  addDetail(list, "Chrome", details.chrome_available ? "installed" : "not found: links open in the default browser");
  if (details.last_handoff) {
    const handoff = details.last_handoff;
    addDetail(
      list,
      "Last link handoff",
      handoff.ok ? `${handoff.handoff.opened}${handoff.handoff.note ? ` (${handoff.handoff.note})` : ""}` : `failed: ${handoff.error}`,
    );
  }
  $("stderr").textContent = details.stderr_tail || "(no output yet)";
}

form.addEventListener("change", (event) => {
  if (event.target.name === "kind") showKind();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearErrors();
  $("saved").textContent = "";
  try {
    const outcome = await invoke("save_settings", { config: collect() });
    $("restart").hidden = !outcome.restart_required;
    $("saved").textContent = outcome.env_override_active
      ? "Saved to the configuration file. The browser choice and appearance apply " +
        "now; the program and workspace stay on the LRH_CONSOLE_* settings for " +
        "this session."
      : outcome.restart_required
        ? "Saved. Restart the server to use the new program or workspace, or so " +
          "other browsers match the appearance."
        : outcome.started
          ? "Saved. Starting the server…"
          : "Saved.";
    await loadSettings();
  } catch (errors) {
    const list = Array.isArray(errors) ? errors : [{ field: "file", message: String(errors) }];
    for (const error of list) {
      const target = form.querySelector(`.field-error[data-field="${error.field}"]`) ||
        form.querySelector('.field-error[data-field="file"]');
      target.textContent = error.message;
    }
    $("saved").textContent = "Not saved. The previous settings are still in effect.";
  }
});

$("restart").addEventListener("click", async () => {
  try {
    await invoke("restart_server");
    $("restart").hidden = true;
    $("saved").textContent = "Restarting the server…";
  } catch (error) {
    $("saved").textContent = `Could not restart: ${error}`;
  }
});

$("reset-window").addEventListener("click", async () => {
  const button = $("reset-window");
  button.disabled = true;
  $("window-status").textContent = "Resetting the window…";
  try {
    await invoke("reset_window_state");
    $("window-status").textContent =
      "The main window is back at its default size and position.";
  } catch (error) {
    $("window-status").textContent = `Could not reset the window: ${error}`;
  } finally {
    button.disabled = false;
  }
});

$("refresh").addEventListener("click", loadDetails);

// Brings a section into view. The app calls this when Settings… or
// Server > Server Details… is chosen while the window is already open, and
// sets `lrhInitialSection` before the page loads when it opens the window;
// that first section is shown once the settings and details have loaded, so
// the scroll and highlight land on the populated page.
window.lrhShowSection = (name) => {
  const target = name === "details" ? $("server-details") : document.body;
  // In the two-column layout each column scrolls on its own; in the narrow
  // one-column layout the page scrolls.
  (name === "details" ? $("server-details") : $("settings-form")).scrollTop = 0;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  target.scrollIntoView({ block: "start", behavior: reduceMotion ? "auto" : "smooth" });
  if (name === "details") {
    target.classList.remove("flash");
    void target.offsetWidth; // restart the animation
    target.classList.add("flash");
  }
};
loadSettings()
  .then(loadDetails)
  .finally(() => {
    if (window.lrhInitialSection === "details") window.lrhShowSection("details");
  });
setInterval(loadDetails, 3000);
