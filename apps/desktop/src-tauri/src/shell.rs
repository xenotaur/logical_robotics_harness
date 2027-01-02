//! The LRH Console shell: windows, menus, navigation policy, and settings.
//!
//! The main window shows either a bundled status page or, while the owned
//! backend runs, that backend's verified loopback origin. Web content there
//! gets no app commands (`capabilities/main-window.json`), and navigation is
//! limited to bundled pages and the current backend's exact origin. External
//! `http(s)` links are handed to a browser instead (rate-limited).
//!
//! The Settings / Server Details window shows only bundled pages and is the
//! one window granted app commands (`capabilities/settings-window.json`).
//!
//! Lifecycle actions run on one worker thread, so they are serialized and
//! never block the UI thread.

use std::ffi::OsString;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU8, Ordering};
use std::sync::mpsc::{self, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread;
use std::time::Duration;

use serde::Serialize;
use tauri::menu::{Menu, MenuItem, PredefinedMenuItem, Submenu};
use tauri::webview::{NewWindowResponse, PageLoadEvent, WebviewWindowBuilder};
use tauri::{AppHandle, Manager, Runtime, Theme, Url, WebviewUrl, WebviewWindow};

use crate::browser::{self, Handoff, RateLimiter};
use crate::profile::Profile;
use crate::settings::{
    self, zoom_percent, zoom_step, Appearance, BrowserChoice, Config, ConfigStore, Display,
    FieldError, SavedWindow, WindowFrame, WindowStateStore, ZoomStore,
};
use crate::supervisor::{ErrorKind, LaunchConfig, State, Status, Supervisor};

/// Label of the one default content window.
pub const MAIN_WINDOW: &str = "main";
/// Label of the Settings / Server Details window.
pub const SETTINGS_WINDOW: &str = "settings";

/// Developer launch override. When any of these is set at startup it wins
/// over the saved configuration for that session. Paths must be absolute;
/// nothing is looked up on PATH.
pub const ENV_EXECUTABLE: &str = "LRH_CONSOLE_LRH_EXECUTABLE";
/// Alternative to [`ENV_EXECUTABLE`]: a Python interpreter that runs
/// `-m lrh.cli.main`, for a source checkout.
pub const ENV_PYTHON: &str = "LRH_CONSOLE_PYTHON";
/// Optional `PYTHONPATH` for the [`ENV_PYTHON`] form (for example `<repo>/src`).
pub const ENV_PYTHONPATH: &str = "LRH_CONSOLE_PYTHONPATH";
/// The workspace to serve.
pub const ENV_WORKSPACE: &str = "LRH_CONSOLE_WORKSPACE";

/// Menu item IDs.
pub mod menu_id {
    pub const SETTINGS: &str = "app-settings";
    pub const QUIT: &str = "app-quit";
    /// One item that reads Start Server or Restart Server with the state.
    pub const START_OR_RESTART: &str = "server-start-or-restart";
    pub const STOP: &str = "server-stop";
    pub const DETAILS: &str = "server-details";
    pub const STATUSBOARD: &str = "view-statusboard";
    pub const WORKSPACE: &str = "view-workspace";
    pub const RELOAD: &str = "view-reload";
    pub const ACTUAL_SIZE: &str = "view-actual-size";
    pub const ZOOM_IN: &str = "view-zoom-in";
    pub const ZOOM_OUT: &str = "view-zoom-out";
    pub const BACK: &str = "view-back";
    pub const FORWARD: &str = "view-forward";
    pub const OPEN_CHROME: &str = "view-open-chrome";
    pub const OPEN_BROWSER: &str = "view-open-browser";
    pub const SHOW_MAIN: &str = "window-show-main";
}

/// How often the worker checks for a backend that exited on its own. A
/// crashed backend's origin stays allowed until the next check (or until the
/// current action finishes), so keep this short.
const STATUS_POLL_INTERVAL: Duration = Duration::from_millis(250);

/// True if any developer launch variable is set.
pub fn dev_settings_present(env: impl Fn(&str) -> Option<OsString>) -> bool {
    [ENV_EXECUTABLE, ENV_PYTHON, ENV_PYTHONPATH, ENV_WORKSPACE]
        .iter()
        .any(|name| env(name).is_some_and(|value| !value.is_empty()))
}

/// Builds a launch config from the developer settings in `env`.
///
/// Exactly one of [`ENV_EXECUTABLE`] or [`ENV_PYTHON`] must be set, plus
/// [`ENV_WORKSPACE`]; every path must be absolute. The error explains what is
/// missing and is safe to show (it names variables, not their values).
pub fn dev_launch_config(env: impl Fn(&str) -> Option<OsString>) -> Result<LaunchConfig, String> {
    let absolute = |name: &str| -> Result<Option<PathBuf>, String> {
        match env(name).filter(|value| !value.is_empty()) {
            None => Ok(None),
            Some(value) => {
                let path = PathBuf::from(value);
                if path.is_absolute() {
                    Ok(Some(path))
                } else {
                    Err(format!("{name} must be an absolute path"))
                }
            }
        }
    };
    let executable = absolute(ENV_EXECUTABLE)?;
    let python = absolute(ENV_PYTHON)?;
    let workspace = absolute(ENV_WORKSPACE)?
        .ok_or_else(|| format!("set {ENV_WORKSPACE} to an absolute LRH workspace path"))?;
    let mut config = match (executable, python) {
        (Some(_), Some(_)) => {
            return Err(format!("set only one of {ENV_EXECUTABLE} or {ENV_PYTHON}"))
        }
        (None, None) => {
            return Err(format!(
                "set {ENV_EXECUTABLE} (or {ENV_PYTHON}) to an absolute path"
            ))
        }
        (Some(executable), None) => LaunchConfig::new(executable, workspace),
        (None, Some(python)) => {
            let mut config = LaunchConfig::new(python, workspace);
            config.program_args = vec!["-m".into(), "lrh.cli.main".into()];
            if let Some(pythonpath) = env(ENV_PYTHONPATH).filter(|value| !value.is_empty()) {
                // A relative entry would resolve against the app's launch
                // directory and could import the wrong checkout.
                if !std::env::split_paths(&pythonpath).all(|entry| entry.is_absolute()) {
                    return Err(format!(
                        "every {ENV_PYTHONPATH} entry must be an absolute path"
                    ));
                }
                config.env.push(("PYTHONPATH".into(), pythonpath));
            }
            config
        }
    };
    // The developer override runs the same interactive mode as saved settings.
    config.serve_args = vec![settings::INTERACTIVE_FLAG.into()];
    // Keep the program path exactly as given. Canonicalizing would resolve a
    // virtualenv's `python` symlink to the base interpreter and lose the venv.
    Ok(config)
}

/// The origin bundled app pages are served from on this platform.
pub fn bundled_base() -> Url {
    #[cfg(windows)]
    let base = "http://tauri.localhost/";
    #[cfg(not(windows))]
    let base = "tauri://localhost/";
    Url::parse(base).expect("bundled base URL")
}

/// True for URLs of pages bundled with the app.
///
/// `tauri://` is not a special scheme, so its `Url::origin()` is opaque and
/// never compares equal; match scheme, host, and port explicitly instead.
pub fn is_bundled(url: &Url) -> bool {
    let base = bundled_base();
    url.scheme() == base.scheme()
        && url.host_str() == base.host_str()
        && url.port_or_known_default() == base.port_or_known_default()
}

/// The bundled status page for a state, with an optional error code.
///
/// Only the state name and a machine error code go in the URL, never a
/// message or stderr text, which can contain local paths.
pub fn status_url(state: &str, code: Option<&str>) -> Url {
    let mut url = bundled_base().join("index.html").expect("status page URL");
    {
        let mut query = url.query_pairs_mut();
        query.append_pair("state", state);
        if let Some(code) = code.filter(|code| is_machine_code(code)) {
            query.append_pair("code", code);
        }
    }
    url
}

fn is_machine_code(code: &str) -> bool {
    !code.is_empty()
        && code.len() <= 64
        && code
            .bytes()
            .all(|byte| byte.is_ascii_lowercase() || byte == b'_')
}

/// Where the main window may navigate: bundled pages, plus the current owned
/// backend's exact origin while it runs. Cloning shares the same policy.
#[derive(Clone, Default)]
pub struct NavigationPolicy {
    backend: Arc<Mutex<Option<Url>>>,
}

impl NavigationPolicy {
    /// True if the main window may load `url`.
    pub fn allows(&self, url: &Url) -> bool {
        if is_bundled(url) {
            return true;
        }
        lock(&self.backend)
            .as_ref()
            .is_some_and(|backend| backend.origin() == url.origin())
    }

    /// Sets the running backend's endpoint, or clears it. A previous origin
    /// is dropped, so a restarted backend's old port is refused.
    pub fn set_backend(&self, endpoint: Option<&Url>) {
        *lock(&self.backend) = endpoint.cloned();
    }

    /// The running backend's endpoint, if any.
    pub fn backend(&self) -> Option<Url> {
        lock(&self.backend).clone()
    }

    /// True if `url` is the frame's gear: exactly [`SETTINGS_PAGE_PATH`] on
    /// the running backend's origin. The shell opens native Settings for it
    /// instead of loading the page.
    pub fn is_settings_request(&self, url: &Url) -> bool {
        url.path() == SETTINGS_PAGE_PATH && self.is_backend_origin(url)
    }

    /// `Some(true)` for the page's Back button, `Some(false)` for Forward,
    /// on the current backend only.
    pub fn history_request(&self, url: &Url) -> Option<bool> {
        if !self.is_backend_origin(url) {
            return None;
        }
        match url.path() {
            HISTORY_BACK_PATH => Some(true),
            HISTORY_FORWARD_PATH => Some(false),
            _ => None,
        }
    }

    fn is_backend_origin(&self, url: &Url) -> bool {
        lock(&self.backend)
            .as_ref()
            .is_some_and(|backend| backend.origin() == url.origin())
    }
}

/// The page's Back and Forward buttons link to these Serve paths
/// (`lrh.ux.frame.HISTORY_BACK_PATH` and `HISTORY_FORWARD_PATH`). The app
/// intercepts them, like the gear, and moves through its own history.
pub const HISTORY_BACK_PATH: &str = "/desktop/back";
pub const HISTORY_FORWARD_PATH: &str = "/desktop/forward";

/// Marks every page in the main window as shown inside the app, so the
/// frame's Back and Forward buttons appear (`lrh.ux.frame.HISTORY_APP_CLASS`).
/// It runs natively before the page's own scripts and needs none of them.
pub const IN_APP_SCRIPT: &str = "(function () {\n  var mark = function () {\n    if (document.documentElement) {\n      document.documentElement.classList.add('lrh-in-app');\n    }\n  };\n  mark();\n  document.addEventListener('DOMContentLoaded', mark);\n})();";

/// The script that greys out the page's Back and Forward buttons to match
/// the app's history. Only booleans are interpolated.
pub fn history_buttons_script(back: bool, forward: bool) -> String {
    format!(
        "(function (state) {{\n  for (var name in state) {{\n    var button = document.querySelector('[data-lrh-history=\"' + name + '\"]');\n    if (!button) continue;\n    button.setAttribute('aria-disabled', state[name] ? 'false' : 'true');\n    if (state[name]) button.removeAttribute('tabindex');\n    else button.setAttribute('tabindex', '-1');\n  }}\n}})({{back: {back}, forward: {forward}}});"
    )
}

/// The Serve path the frame's gear links to (`lrh.ux.frame.SETTINGS_PATH`).
/// In a browser it is a read-only display and about page.
pub const SETTINGS_PAGE_PATH: &str = "/settings";

/// The main window's Back/Forward history, kept by the app.
///
/// The webview's own history also holds bundled status pages ("Starting…",
/// "Stopping…") and pages of earlier backends, which Back must never reach.
/// This one records only pages on the current backend's origin. Any other
/// navigation, such as the status page every start, restart, stop, or Quit
/// shows, ends it, so a restarted backend never revisits old pages even on
/// the same port. Every move is still checked by [`NavigationPolicy`].
///
/// Navigations are observed through the main window's navigation handler,
/// which also sees the webview's own Back (the Delete key or a gesture) and
/// sees rapid moves late. A navigation to the page just behind or ahead is
/// therefore taken as that move, not as a new page; a link to the previous
/// page (Serve's "Back to project viewer") acts as Back too. Pages are
/// recorded without their fragment, so in-page anchor links are not pages.
/// The handler cannot tell subframes apart; Serve's pages have none.
#[derive(Debug, Default)]
pub struct PageHistory {
    /// The backend endpoint whose origin the recorded pages belong to.
    origin: Option<Url>,
    back: Vec<Url>,
    current: Option<Url>,
    forward: Vec<Url>,
    /// The stacks as they were before the last new page was recorded, so a
    /// navigation that turns out to be a download can be undone.
    before_last: Option<(Vec<Url>, Option<Url>, Vec<Url>)>,
}

impl PageHistory {
    /// The most pages remembered in each direction.
    const LIMIT: usize = 100;

    /// Records an allowed main-window navigation to `url` while `backend`
    /// runs. A navigation anywhere but the backend's origin ends the history.
    pub fn visited(&mut self, url: &Url, backend: Option<&Url>) {
        let mut url = url.clone();
        url.set_fragment(None);
        let url = &url;
        let Some(backend) = backend.filter(|backend| backend.origin() == url.origin()) else {
            *self = PageHistory::default();
            return;
        };
        if !self.belongs_to(Some(backend)) {
            *self = PageHistory {
                origin: Some(backend.clone()),
                ..PageHistory::default()
            };
        }
        if self.current.as_ref() == Some(url) {
            // A reload, or the page a Back/Forward move already went to.
            return;
        }
        self.before_last = None;
        if self.back.last() == Some(url) {
            self.shift(true);
            return;
        }
        if self.forward.last() == Some(url) {
            self.shift(false);
            return;
        }
        self.before_last = Some((
            self.back.clone(),
            self.current.clone(),
            self.forward.clone(),
        ));
        if let Some(previous) = self.current.replace(url.clone()) {
            push_bounded(&mut self.back, previous);
        }
        self.forward.clear();
    }

    /// Undoes the record of `url` when its navigation became a download.
    ///
    /// The navigation handler sees a `?download=1` link before the response
    /// shows it is a download, which the app hands to the browser instead of
    /// displaying, so the page on screen never changed.
    pub fn download_started(&mut self, url: &Url) {
        let mut url = url.clone();
        url.set_fragment(None);
        if self.current.as_ref() == Some(&url) {
            if let Some((back, current, forward)) = self.before_last.take() {
                self.back = back;
                self.current = current;
                self.forward = forward;
            }
        }
    }

    /// True if Back has a page to go to on the current backend.
    pub fn can_go_back(&self, backend: Option<&Url>) -> bool {
        self.belongs_to(backend) && !self.back.is_empty()
    }

    /// True if Forward has a page to go to on the current backend.
    pub fn can_go_forward(&self, backend: Option<&Url>) -> bool {
        self.belongs_to(backend) && !self.forward.is_empty()
    }

    /// Moves back one page and returns it, if there is one on `backend`.
    pub fn go_back(&mut self, backend: Option<&Url>) -> Option<Url> {
        self.step(backend, true)
    }

    /// Moves forward one page and returns it, if there is one on `backend`.
    pub fn go_forward(&mut self, backend: Option<&Url>) -> Option<Url> {
        self.step(backend, false)
    }

    fn step(&mut self, backend: Option<&Url>, back: bool) -> Option<Url> {
        self.before_last = None;
        if !self.belongs_to(backend) {
            // The backend stopped or changed: these pages are gone.
            *self = PageHistory::default();
            return None;
        }
        self.shift(back)
    }

    /// Makes the page behind (or ahead) current and returns it.
    fn shift(&mut self, back: bool) -> Option<Url> {
        let (from, to) = if back {
            (&mut self.back, &mut self.forward)
        } else {
            (&mut self.forward, &mut self.back)
        };
        let target = from.pop()?;
        if let Some(current) = self.current.replace(target.clone()) {
            push_bounded(to, current);
        }
        Some(target)
    }

    fn belongs_to(&self, backend: Option<&Url>) -> bool {
        matches!(
            (&self.origin, backend),
            (Some(origin), Some(backend)) if origin.origin() == backend.origin()
        )
    }
}

fn push_bounded(pages: &mut Vec<Url>, page: Url) {
    pages.push(page);
    if pages.len() > PageHistory::LIMIT {
        pages.remove(0);
    }
}

/// The Back and Forward menu items, in that order.
type HistoryItems<R> = [MenuItem<R>; 2];

/// The main window's history together with the Back and Forward menu items
/// it enables. Cloning shares the same history.
pub struct MainWindowHistory<R: Runtime> {
    pages: Arc<Mutex<PageHistory>>,
    items: Option<HistoryItems<R>>,
}

impl<R: Runtime> Clone for MainWindowHistory<R> {
    fn clone(&self) -> Self {
        MainWindowHistory {
            pages: Arc::clone(&self.pages),
            items: self.items.clone(),
        }
    }
}

impl<R: Runtime> Default for MainWindowHistory<R> {
    /// A history with no menu items, for tests and headless use.
    fn default() -> Self {
        MainWindowHistory {
            pages: Arc::default(),
            items: None,
        }
    }
}

impl<R: Runtime> MainWindowHistory<R> {
    /// Records an allowed navigation and updates Back and Forward.
    fn record(&self, url: &Url, backend: Option<&Url>) {
        let mut pages = lock(&self.pages);
        pages.visited(url, backend);
        self.refresh(&pages, backend);
    }

    /// Undoes the record of a navigation that became a download.
    fn download_started(&self, url: &Url, backend: Option<&Url>) {
        let mut pages = lock(&self.pages);
        pages.download_started(url);
        self.refresh(&pages, backend);
    }

    fn refresh(&self, pages: &PageHistory, backend: Option<&Url>) {
        if let Some([back, forward]) = &self.items {
            let _ = back.set_enabled(pages.can_go_back(backend));
            let _ = forward.set_enabled(pages.can_go_forward(backend));
        }
    }
}

/// Which way a menu item moves through the history: `Some(true)` for Back,
/// `Some(false)` for Forward, `None` for any other item.
fn history_direction(id: &str) -> Option<bool> {
    match id {
        menu_id::BACK => Some(true),
        menu_id::FORWARD => Some(false),
        _ => None,
    }
}

/// Moves through `pages` and returns the page to show, only if the current
/// policy allows it.
fn history_target(pages: &mut PageHistory, policy: &NavigationPolicy, back: bool) -> Option<Url> {
    let backend = policy.backend();
    let target = if back {
        pages.go_back(backend.as_ref())
    } else {
        pages.go_forward(backend.as_ref())
    };
    target.filter(|url| policy.allows(url))
}

/// True for a link that should open in a browser rather than in the app: a
/// valid `http(s)` URL on a non-loopback host. Loopback links are never
/// handed off, so a stale backend port is not opened in a browser either.
pub fn is_external_link(url: &Url) -> bool {
    browser::validate_url(url).is_ok() && !is_local_host(url)
}

/// True for loopback, unspecified, and `localhost` hosts (any spelling).
fn is_local_host(url: &Url) -> bool {
    let Some(host) = url.host_str() else {
        return true;
    };
    let host = host
        .trim_start_matches('[')
        .trim_end_matches(']')
        .trim_end_matches('.')
        .to_ascii_lowercase();
    match host.parse::<std::net::IpAddr>() {
        Ok(std::net::IpAddr::V4(ip)) => ip.is_loopback() || ip.is_unspecified(),
        Ok(std::net::IpAddr::V6(ip)) => {
            ip.is_loopback()
                || ip.is_unspecified()
                || ip
                    .to_ipv4_mapped()
                    .is_some_and(|v4| v4.is_loopback() || v4.is_unspecified())
        }
        Err(_) => host == "localhost" || host.ends_with(".localhost"),
    }
}

/// Popups and `target=_blank` links never open inside the app.
pub fn new_window_response<R: Runtime>(_url: &Url) -> NewWindowResponse<R> {
    NewWindowResponse::Deny
}

/// Opens an allowlisted session link. The default is the real opener; unit
/// tests substitute one so that no test ever launches an application.
type SessionOpener = fn(&Url) -> Result<Handoff, String>;

/// Hands external links to the browser, and allowlisted agent-session deep
/// links to their desktop app, at most one per second in total.
#[derive(Default)]
pub struct LinkHandoff {
    /// Limits handoffs that page content triggers.
    limiter: RateLimiter,
    /// Limits menu-triggered handoffs separately, so a recent link handoff
    /// never swallows an explicit menu choice.
    menu_limiter: RateLimiter,
    browser: Mutex<BrowserChoice>,
    last: Mutex<Option<Result<Handoff, String>>>,
    /// `None` means [`browser::open_session_link`].
    session_opener: Mutex<Option<SessionOpener>>,
}

impl LinkHandoff {
    /// Opens `url` on a background thread if the rate limit allows: in the
    /// chosen browser when it is an external web link, or in its vendor's
    /// desktop app when it is an allowlisted session deep link. Anything else
    /// is ignored.
    pub fn offer(self: &Arc<Self>, url: &Url) {
        if is_external_link(url) {
            if self.limiter.try_acquire() {
                self.open_now(url.clone());
            }
            return;
        }
        if browser::validate_session_link(url).is_ok() && self.limiter.try_acquire() {
            self.open_session_now(url.clone());
        }
    }

    fn open_session_now(self: &Arc<Self>, url: Url) {
        let opener = (*lock(&self.session_opener)).unwrap_or(browser::open_session_link);
        let this = Arc::clone(self);
        thread::spawn(move || {
            *lock(&this.last) = Some(opener(&url));
        });
    }

    #[cfg(test)]
    fn set_session_opener(&self, opener: SessionOpener) {
        *lock(&self.session_opener) = Some(opener);
    }

    /// Opens `url` without the external-link filter (menu actions on the
    /// backend's own pages). Still validated and rate-limited.
    fn open_requested(self: &Arc<Self>, url: Url, choice: BrowserChoice) {
        if !self.menu_limiter.try_acquire() {
            return;
        }
        let this = Arc::clone(self);
        thread::spawn(move || {
            *lock(&this.last) = Some(browser::open(&url, choice));
        });
    }

    /// Hands a download to the browser (validated and rate-limited); the app
    /// itself never downloads.
    pub fn offer_download(self: &Arc<Self>, url: &Url) {
        if browser::validate_url(url).is_err() || !self.limiter.try_acquire() {
            return;
        }
        self.open_now(url.clone());
    }

    fn open_now(self: &Arc<Self>, url: Url) {
        let choice = *lock(&self.browser);
        let this = Arc::clone(self);
        thread::spawn(move || {
            *lock(&this.last) = Some(browser::open(&url, choice));
        });
    }

    fn set_browser(&self, choice: BrowserChoice) {
        *lock(&self.browser) = choice;
    }

    fn last(&self) -> Option<Result<Handoff, String>> {
        lock(&self.last).clone()
    }
}

/// Which menu items are enabled.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct MenuEnablement {
    pub start: bool,
    pub stop: bool,
    pub restart: bool,
    /// Statusboard, Workspace, Open in Chrome, and Open in Browser.
    pub running_views: bool,
}

impl MenuEnablement {
    /// Every server action disabled, while one is in progress.
    pub const BUSY: MenuEnablement = MenuEnablement {
        start: false,
        stop: false,
        restart: false,
        running_views: false,
    };

    /// The enablement for a settled supervisor state.
    pub fn for_state(state: State, configured: bool) -> Self {
        match state {
            State::Running => MenuEnablement {
                start: false,
                stop: true,
                restart: true,
                running_views: true,
            },
            State::Starting | State::Stopping => Self::BUSY,
            State::Stopped | State::Failed => MenuEnablement {
                start: configured,
                stop: false,
                restart: false,
                running_views: false,
            },
        }
    }
}

/// The statusboard, LRH Console's home view, relative to the backend's root.
const HOME_PAGE: &str = "meta";

/// The home page on the backend at `root` (the handshake URL).
pub fn home_page(root: &str) -> Option<Url> {
    Url::parse(root).ok()?.join(HOME_PAGE).ok()
}

/// The page the main window should show for a supervisor status.
pub fn page_for_status(status: &Status, configured: bool) -> Url {
    match (status.state, &status.handshake) {
        (State::Running, Some(handshake)) => {
            home_page(&handshake.url).unwrap_or_else(|| status_url("failed", None))
        }
        (State::Starting, _) => status_url("starting", None),
        (State::Stopping, _) => status_url("stopping", None),
        (State::Failed, _) | (State::Running, None) => match &status.last_error {
            Some(error)
                if matches!(
                    error.kind,
                    ErrorKind::IncompatibleBackend
                        | ErrorKind::WorkspaceMismatch
                        | ErrorKind::NonLoopbackEndpoint
                        | ErrorKind::LaunchIdMismatch
                ) =>
            {
                status_url("incompatible", Some(error.kind.code()))
            }
            Some(error) => status_url("failed", Some(&failure_code(error))),
            None => status_url("failed", None),
        },
        (State::Stopped, _) if !configured => status_url("setup", None),
        (State::Stopped, _) => status_url("stopped", None),
    }
}

/// The page the main window should show, given the profile: an unusable one
/// keeps its own page, so a status check never turns it into the setup page.
pub fn main_page(profile: &Profile, status: &Status, configured: bool) -> Url {
    match profile {
        Profile::Invalid => status_url(BAD_PROFILE_PAGE, None),
        _ => page_for_status(status, configured),
    }
}

/// The most specific machine code for a failure: the backend's own code
/// (for example `workspace_not_lrh_project`) when it reported one.
fn failure_code(error: &crate::supervisor::SupervisorError) -> String {
    error
        .backend_error
        .as_ref()
        .and_then(|backend| backend.get("code"))
        .and_then(|code| code.as_str())
        .filter(|code| is_machine_code(code))
        .unwrap_or(error.kind.code())
        .to_string()
}

/// A serialized lifecycle action.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Start,
    Stop,
    Restart,
}

/// Where the running configuration came from.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum ConfigSource {
    /// No configuration yet: first run, or the saved file is unusable.
    None,
    /// The saved configuration file.
    File,
    /// The developer environment override.
    Environment,
}

/// The shortcut of the one Start Server / Restart Server item. One item, so
/// the shortcut never moves: on macOS, muda 0.20 cannot clear a menu item's
/// key equivalent, so a shortcut moved between two items would stay on both
/// and the disabled one would swallow it.
pub const SERVER_SHORTCUT: &str = "CmdOrCtrl+Shift+I";

/// Page zoom shortcuts, as in Claude and Chrome. Statusboard moved from ⌘0
/// to ⌘⇧H ("home") so Actual Size can have ⌘0. One shortcut per item: Zoom
/// In is ⌘=, the key beside Zoom Out's ⌘−.
pub const ZOOM_IN_SHORTCUT: &str = "CmdOrCtrl+=";
pub const ZOOM_OUT_SHORTCUT: &str = "CmdOrCtrl+-";
pub const ACTUAL_SIZE_SHORTCUT: &str = "CmdOrCtrl+0";
pub const STATUSBOARD_SHORTCUT: &str = "CmdOrCtrl+Shift+H";

/// The Actual Size item's label, which shows the level when it is not 100%.
pub fn actual_size_label(level: f64) -> String {
    match zoom_percent(level) {
        100 => "Actual Size".to_string(),
        percent => format!("Actual Size ({percent}%)"),
    }
}

/// The zoom menu item whose label shows the level.
struct ZoomItems<R: Runtime> {
    actual_size: MenuItem<R>,
}

/// The confirmation shown before a restart, which reloads the page.
pub const RESTART_PROMPT: &str = "Restart the server? The current page will reload.";

/// What the Start Server / Restart Server item does for an enablement:
/// start a stopped server, restart (after asking) a running one, or nothing
/// while the server is busy or there is nothing to start.
pub fn server_item_action(enablement: MenuEnablement) -> Option<Action> {
    if enablement.restart {
        Some(Action::Restart)
    } else if enablement.start {
        Some(Action::Start)
    } else {
        None
    }
}

/// The item's label for an action; while busy it keeps its last label.
pub fn server_item_label(action: Action) -> &'static str {
    match action {
        Action::Restart => "Restart Server",
        _ => "Start Server",
    }
}

/// Keeps a restart from being asked for twice. It is held from the moment
/// the confirmation opens until the worker claims the confirmed restart (and
/// disables the menu item), so a second press in between does nothing. A
/// restart from elsewhere (Settings) does not release an open prompt.
#[derive(Debug, Default)]
pub struct RestartGuard(AtomicU8);

const GUARD_IDLE: u8 = 0;
const GUARD_ASKING: u8 = 1;
const GUARD_CONFIRMED: u8 = 2;

impl RestartGuard {
    /// Takes the guard to open a confirmation; false if one is already open
    /// or a confirmed restart is not yet claimed.
    pub fn begin(&self) -> bool {
        self.0
            .compare_exchange(GUARD_IDLE, GUARD_ASKING, Ordering::SeqCst, Ordering::SeqCst)
            .is_ok()
    }

    /// Records the answer and says whether to request the restart. A
    /// confirmed restart keeps the guard until [`RestartGuard::claimed`];
    /// anything else releases it now.
    pub fn answered(&self, restart: bool, running: bool) -> bool {
        let request = restart && running;
        let next = if request { GUARD_CONFIRMED } else { GUARD_IDLE };
        self.0.store(next, Ordering::SeqCst);
        request
    }

    /// The worker has taken a restart. Releases only a confirmed one, so an
    /// open prompt stays the only one.
    pub fn claimed(&self) {
        let _ = self.0.compare_exchange(
            GUARD_CONFIRMED,
            GUARD_IDLE,
            Ordering::SeqCst,
            Ordering::SeqCst,
        );
    }
}

/// Handles to the menu items whose enablement follows state.
struct StateItems<R: Runtime> {
    /// Start Server or Restart Server, with [`SERVER_SHORTCUT`].
    run: MenuItem<R>,
    stop: MenuItem<R>,
    running_views: Vec<MenuItem<R>>,
}

impl<R: Runtime> StateItems<R> {
    fn apply(&self, enablement: MenuEnablement) {
        let action = server_item_action(enablement);
        let _ = self.run.set_enabled(action.is_some());
        if let Some(action) = action {
            let _ = self.run.set_text(server_item_label(action));
        }
        let _ = self.stop.set_enabled(enablement.stop);
        for item in &self.running_views {
            let _ = item.set_enabled(enablement.running_views);
        }
    }
}

/// App-wide shell state, stored with [`Manager::manage`].
pub struct ShellState {
    pub supervisor: Arc<Supervisor>,
    pub policy: NavigationPolicy,
    pub links: Arc<LinkHandoff>,
    profile: Profile,
    history: Arc<Mutex<PageHistory>>,
    store: Option<ConfigStore>,
    config: Mutex<Option<Config>>,
    source: Mutex<ConfigSource>,
    /// Why the saved configuration could not be used, if it could not.
    problem: Mutex<Option<String>>,
    chrome_available: bool,
    actions: Mutex<Sender<Action>>,
    exiting: AtomicBool,
    /// The main window's page zoom level, and where it is remembered.
    zoom: Mutex<f64>,
    zoom_store: Option<ZoomStore>,
    /// Held while the restart confirmation is open or a confirmed restart is
    /// not yet claimed by the worker.
    confirming: RestartGuard,
    /// The main window's loading cue, so View > Reload can mark its load.
    cue: Arc<LoadingCue>,
    /// Where the main window's frame is remembered, if there is a config dir.
    window_state: Option<WindowStateStore>,
    window_saver: Arc<WindowSaver>,
}

impl ShellState {
    /// Queues a lifecycle action for the worker. Actions run one at a time.
    pub fn request(&self, action: Action) {
        let _ = lock(&self.actions).send(action);
    }

    /// Stops the owned backend and refuses any later launch. Used on Quit:
    /// a Start or Restart still queued for the worker then fails instead of
    /// spawning a new backend.
    pub fn shutdown(&self) {
        self.supervisor.shutdown();
    }

    /// Marks the app as exiting. Returns true the first time only.
    pub fn begin_exit(&self) -> bool {
        !self.exiting.swap(true, Ordering::SeqCst)
    }
}

/// The main window's title and what is added while a slow navigation loads.
const MAIN_TITLE: &str = "LRH Console";
const TITLE_LOADING: &str = " \u{2014} Loading\u{2026}";
const SETTINGS_TITLE: &str = "LRH Console Settings";
/// How long a navigation runs before the loading cue shows.
const LOADING_CUE_DELAY: Duration = Duration::from_millis(300);
/// A cue still showing this long after it started is cleared. WebKit reports
/// no failed loads (connection refused, a stopped backend), so this bounds
/// how long one can show "Loading…"; a working load finishes long before.
const LOADING_CUE_GIVE_UP: Duration = Duration::from_secs(20);
/// How often a showing cue's timer checks whether its load has ended.
const LOADING_CUE_POLL: Duration = Duration::from_millis(500);

/// Whether a slow main-window navigation is in progress.
///
/// The cue starts when a navigation is allowed, which on macOS is the only
/// signal at click time: WebKit reports a page load as started only when its
/// response arrives, after the server has done its work. It ends when the
/// load finishes, a download takes over, the next navigation starts, or the
/// give-up time passes. Each navigation gets a new token, so a stale timer
/// never shows or clears the cue of a later one. A late `Finished` from an
/// earlier load can end a newer cue early; that only ever hides the cue,
/// never leaves it stuck.
#[derive(Debug, Default)]
pub struct LoadingCue {
    state: Mutex<CueState>,
}

#[derive(Debug, Default)]
struct CueState {
    token: u64,
    active: bool,
    /// The next navigation is a Reload of the current URL, which WebKit
    /// treats as a full load even when that URL has a fragment.
    reload: bool,
}

fn without_fragment(url: &Url) -> Url {
    let mut url = url.clone();
    url.set_fragment(None);
    url
}

impl LoadingCue {
    /// Starts tracking a navigation to `url`, returning its token, or None
    /// for a jump within `live`, the page showing now (in-page jumps never
    /// finish loading). `live` is the webview's current URL, which reflects
    /// `history.replaceState`.
    pub fn begin(&self, url: &Url, live: Option<&Url>) -> Option<u64> {
        let mut state = lock(&self.state);
        let reload = std::mem::take(&mut state.reload);
        let in_page = !reload
            && url.fragment().is_some()
            && live.is_some_and(|live| without_fragment(live) == without_fragment(url));
        if in_page {
            return None;
        }
        state.token += 1;
        state.active = true;
        Some(state.token)
    }

    /// Marks the next navigation as View > Reload, so it is never mistaken
    /// for an in-page jump: reloading `/meta#x` reloads the whole page.
    pub fn expect_reload(&self) {
        lock(&self.state).reload = true;
    }

    /// A new navigation to `url`: ends any navigation in progress (so its
    /// cue never outlives it, even when the new one is an in-page jump), then
    /// starts tracking this one. Returns whether a navigation was ended, and
    /// the new one's token (None for an in-page jump).
    ///
    /// Assumes main-frame navigations only: wry passes every frame's
    /// navigation here and WebKit re-asks on server redirects, so an iframe
    /// or a 30x would end and restart the cue. Served pages use neither. An
    /// in-page jump made during a slow load also ends that load's cue early,
    /// which only ever hides the cue, never leaves it stuck.
    pub fn navigate(&self, url: &Url, live: Option<&Url>) -> (bool, Option<u64>) {
        let ended = self.end();
        (ended, self.begin(url, live))
    }

    /// Ends whichever navigation is in progress. Returns whether one was.
    pub fn end(&self) -> bool {
        let mut state = lock(&self.state);
        let was_active = state.active;
        state.active = false;
        state.token += 1;
        was_active
    }

    /// Ends navigation `token` only if it is still the one in progress, in
    /// one step, so a newer navigation is never cancelled by an old timer.
    pub fn end_if(&self, token: u64) -> bool {
        let mut state = lock(&self.state);
        if !(state.active && state.token == token) {
            return false;
        }
        state.active = false;
        state.token += 1;
        true
    }

    /// Whether the navigation with `token` is still the one in progress.
    pub fn is_current(&self, token: u64) -> bool {
        let state = lock(&self.state);
        state.active && state.token == token
    }
}

fn set_main_title<R: Runtime>(window: &WebviewWindow<R>, loading: bool) {
    let _ = window.set_title(&main_title(&profile_of(window), loading));
}

fn main_title(profile: &Profile, loading: bool) -> String {
    let mut title = profile.titled(MAIN_TITLE);
    if loading {
        title.push_str(TITLE_LOADING);
    }
    title
}

/// The profile the app runs under; the default where none was registered.
fn profile_of<R: Runtime, M: Manager<R>>(manager: &M) -> Profile {
    manager
        .try_state::<Profile>()
        .map(|profile| profile.inner().clone())
        .unwrap_or_default()
}

/// Keeps a profile's web data to itself: its own data store for a named
/// profile, and nothing kept at all for a profile that cannot be used.
fn with_web_data<'a, R: Runtime, M: Manager<R>>(
    builder: WebviewWindowBuilder<'a, R, M>,
    profile: &Profile,
) -> WebviewWindowBuilder<'a, R, M> {
    match (profile, profile.data_store_identifier()) {
        (_, Some(identifier)) => builder.data_store_identifier(identifier),
        (Profile::Invalid, None) => builder.incognito(true),
        _ => builder,
    }
}

/// Shows the cue if navigation `token` is still running after the delay, and
/// clears it if the load has not finished by the give-up time.
///
/// Every check-and-set runs on the main thread, where the navigation,
/// page-load, and download handlers also run, so a load that finishes while
/// the timer is deciding can never leave "Loading…" behind.
fn schedule_loading_cue<R: Runtime>(app: AppHandle<R>, cue: Arc<LoadingCue>, token: u64) {
    thread::spawn(move || {
        thread::sleep(LOADING_CUE_DELAY);
        if !cue.is_current(token) {
            return;
        }
        let (show_app, show_cue) = (app.clone(), Arc::clone(&cue));
        let _ = app.run_on_main_thread(move || {
            if show_cue.is_current(token) {
                if let Some(window) = show_app.get_webview_window(MAIN_WINDOW) {
                    set_main_title(&window, true);
                }
            }
        });
        let mut waited = LOADING_CUE_DELAY;
        while waited < LOADING_CUE_GIVE_UP {
            thread::sleep(LOADING_CUE_POLL);
            waited += LOADING_CUE_POLL;
            if !cue.is_current(token) {
                return;
            }
        }
        let (clear_app, clear_cue) = (app.clone(), Arc::clone(&cue));
        let _ = app.run_on_main_thread(move || {
            if clear_cue.end_if(token) {
                if let Some(window) = clear_app.get_webview_window(MAIN_WINDOW) {
                    set_main_title(&window, false);
                }
            }
        });
    });
}

/// Builds the main window with the navigation, handoff, and popup policy.
pub fn build_main_window<R: Runtime, M: Manager<R>>(
    manager: &M,
    policy: NavigationPolicy,
    links: Arc<LinkHandoff>,
    history: MainWindowHistory<R>,
    initial: &Url,
    cue: Arc<LoadingCue>,
    frame: WindowFrame,
) -> tauri::Result<WebviewWindow<R>> {
    let path = initial
        .as_str()
        .strip_prefix(bundled_base().as_str())
        .unwrap_or("index.html")
        .to_string();
    let popup_links = Arc::clone(&links);
    let download_links = Arc::clone(&links);
    let app = manager.app_handle().clone();
    let gear_limiter = RateLimiter::default();
    let download_history = history.clone();
    let download_policy = policy.clone();
    let load_cue = Arc::clone(&cue);
    let download_cue = Arc::clone(&cue);
    let cue_app = app.clone();
    let profile = profile_of(manager);
    let builder =
        WebviewWindowBuilder::new(manager, MAIN_WINDOW, WebviewUrl::App(PathBuf::from(path)));
    with_web_data(builder, &profile)
        .title(main_title(&profile, false))
        .inner_size(frame.width, frame.height)
        .position(frame.x, frame.y)
        .on_navigation(move |url| {
            // The gear opens native Settings; the page never loads here and
            // the main window gains no capability. Rate-limited like links.
            if policy.is_settings_request(url) {
                if gear_limiter.try_acquire() {
                    let handle = app.clone();
                    let _ = app.run_on_main_thread(move || {
                        show_settings(&handle, SettingsSection::Settings);
                    });
                }
                return false;
            }
            // The page's Back and Forward buttons do what the View menu does.
            if let Some(back) = policy.history_request(url) {
                let handle = app.clone();
                let _ = app.run_on_main_thread(move || {
                    let id = if back {
                        menu_id::BACK
                    } else {
                        menu_id::FORWARD
                    };
                    handle_menu(&handle, id);
                });
                return false;
            }
            if policy.allows(url) {
                history.record(url, policy.backend().as_ref());
                // Navigation decisions run on the main thread, like every
                // other cue check-and-set.
                let window = cue_app.get_webview_window(MAIN_WINDOW);
                let live = window.as_ref().and_then(|window| window.url().ok());
                let (ended, token) = cue.navigate(url, live.as_ref());
                if ended {
                    if let Some(window) = &window {
                        set_main_title(window, false);
                    }
                }
                if let Some(token) = token {
                    schedule_loading_cue(cue_app.clone(), Arc::clone(&cue), token);
                }
                return true;
            }
            links.offer(url);
            false
        })
        .on_new_window(move |url, _features| {
            popup_links.offer(&url);
            new_window_response(&url)
        })
        // Downloads (Serve's `?download=1` prompt Markdown) open in the
        // browser, which saves them; the app never writes files itself.
        .initialization_script(IN_APP_SCRIPT)
        .on_page_load(move |window, payload| {
            if payload.event() != PageLoadEvent::Finished {
                return;
            }
            if load_cue.end() {
                set_main_title(&window, false);
            }
            // Grey out the page's Back and Forward to match the menu.
            if let Some(state) = window.try_state::<ShellState>() {
                let backend = state.policy.backend();
                let (back, forward) = {
                    let pages = lock(&state.history);
                    (
                        pages.can_go_back(backend.as_ref()),
                        pages.can_go_forward(backend.as_ref()),
                    )
                };
                let _ = window.eval(history_buttons_script(back, forward));
            }
        })
        .on_download(move |webview, event| {
            if let tauri::webview::DownloadEvent::Requested { url, .. } = event {
                // A download replaces the navigation, which then never finishes.
                if download_cue.end() {
                    let window = webview.window();
                    let _ = window.set_title(&main_title(&profile_of(&window), false));
                }
                download_history.download_started(&url, download_policy.backend().as_ref());
                download_links.offer_download(&url);
            }
            false
        })
        .build()
}

/// The part of the Settings / Server Details window a menu item shows.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SettingsSection {
    /// The settings form, at the top.
    Settings,
    /// Server Details.
    Details,
}

impl SettingsSection {
    /// The section a menu item shows, if it is Settings… or Server Details….
    pub fn for_menu(id: &str) -> Option<Self> {
        match id {
            menu_id::SETTINGS => Some(SettingsSection::Settings),
            menu_id::DETAILS => Some(SettingsSection::Details),
            _ => None,
        }
    }

    fn name(self) -> &'static str {
        match self {
            SettingsSection::Settings => "settings",
            SettingsSection::Details => "details",
        }
    }

    /// Script that brings the section into view in an open window. It calls
    /// a function of the bundled page only; no app command is involved.
    fn show_script(self) -> String {
        format!(
            "window.lrhShowSection && window.lrhShowSection({:?});",
            self.name()
        )
    }
}

/// Builds the Settings / Server Details window, showing `section` first. It
/// may show only bundled pages and never opens popups.
pub fn build_settings_window<R: Runtime, M: Manager<R>>(
    manager: &M,
    section: SettingsSection,
) -> tauri::Result<WebviewWindow<R>> {
    let profile = profile_of(manager);
    let builder = WebviewWindowBuilder::new(
        manager,
        SETTINGS_WINDOW,
        WebviewUrl::App(PathBuf::from("settings.html")),
    );
    with_web_data(builder, &profile)
        .title(profile.titled(SETTINGS_TITLE))
        // Two columns: every field, both buttons, and the details fit without
        // scrolling on a 1440×900 display.
        .inner_size(1120.0, 760.0)
        .initialization_script(format!("window.lrhInitialSection = {:?};", section.name()))
        .on_navigation(is_bundled)
        .on_new_window(|url, _features| new_window_response(&url))
        .on_download(|_webview, _event| false)
        .build()
}

/// Shows the Settings window at `section`, creating it once and focusing it
/// afterwards.
pub fn show_settings<R: Runtime>(app: &AppHandle<R>, section: SettingsSection) {
    if let Some(window) = app.get_webview_window(SETTINGS_WINDOW) {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
        let _ = window.eval(section.show_script());
        return;
    }
    if let Err(error) = build_settings_window(app, section) {
        eprintln!("LRH Console: could not open Settings: {error}");
    }
}

/// The app menu and the items whose state follows the app.
type BuiltMenu<R> = (Menu<R>, StateItems<R>, HistoryItems<R>, ZoomItems<R>);

/// Builds the app menu: the platform app menu, Edit, Server, View, Window.
fn build_menu<R: Runtime>(
    app: &AppHandle<R>,
    chrome_available: bool,
    zoom: f64,
) -> tauri::Result<BuiltMenu<R>> {
    let item = |id: &str, text: &str, enabled: bool, accelerator: Option<&str>| {
        MenuItem::with_id(app, id, text, enabled, accelerator)
    };
    let chrome_label = if chrome_available {
        "Open in Chrome"
    } else {
        "Open in Chrome (not found: uses default browser)"
    };
    let items = StateItems {
        run: item(
            menu_id::START_OR_RESTART,
            "Start Server",
            false,
            Some(SERVER_SHORTCUT),
        )?,
        stop: item(menu_id::STOP, "Stop Server", false, None)?,
        running_views: vec![
            item(
                menu_id::STATUSBOARD,
                "Statusboard",
                false,
                Some(STATUSBOARD_SHORTCUT),
            )?,
            item(
                menu_id::WORKSPACE,
                "Workspace",
                false,
                Some("CmdOrCtrl+Shift+0"),
            )?,
            item(menu_id::OPEN_CHROME, chrome_label, false, None)?,
            item(
                menu_id::OPEN_BROWSER,
                "Open in Default Browser",
                false,
                None,
            )?,
        ],
    };
    let settings = item(menu_id::SETTINGS, "Settings…", true, Some("CmdOrCtrl+,"))?;
    let details = item(
        menu_id::DETAILS,
        "Server Details…",
        true,
        Some("CmdOrCtrl+I"),
    )?;
    let reload = item(menu_id::RELOAD, "Reload", true, Some("CmdOrCtrl+R"))?;
    let actual_size = item(
        menu_id::ACTUAL_SIZE,
        &actual_size_label(zoom),
        true,
        Some(ACTUAL_SIZE_SHORTCUT),
    )?;
    let zoom_in = item(menu_id::ZOOM_IN, "Zoom In", true, Some(ZOOM_IN_SHORTCUT))?;
    let zoom_out = item(menu_id::ZOOM_OUT, "Zoom Out", true, Some(ZOOM_OUT_SHORTCUT))?;
    // Enabled by the main window's history as pages are visited.
    let back = item(menu_id::BACK, "Back", false, Some("CmdOrCtrl+["))?;
    let forward = item(menu_id::FORWARD, "Forward", false, Some("CmdOrCtrl+]"))?;
    let show_main = item(
        menu_id::SHOW_MAIN,
        "LRH Console Window",
        true,
        Some("CmdOrCtrl+1"),
    )?;
    let app_menu = Submenu::with_items(
        app,
        "LRH Console",
        true,
        &[
            &PredefinedMenuItem::about(app, None, None)?,
            &PredefinedMenuItem::separator(app)?,
            &settings,
            &PredefinedMenuItem::separator(app)?,
        ],
    )?;
    // Hide, Hide Others, and Show All exist only on macOS.
    #[cfg(target_os = "macos")]
    app_menu.append_items(&[
        &PredefinedMenuItem::hide(app, None)?,
        &PredefinedMenuItem::hide_others(app, None)?,
        &PredefinedMenuItem::show_all(app, None)?,
        &PredefinedMenuItem::separator(app)?,
    ])?;
    // A custom Quit: the predefined one sends `terminate:`, which skips
    // ExitRequested, so the "Stopping…" page and the off-main-thread stop
    // would never run.
    app_menu.append(&item(
        menu_id::QUIT,
        "Quit LRH Console",
        true,
        Some("CmdOrCtrl+Q"),
    )?)?;
    let edit = Submenu::with_items(
        app,
        "Edit",
        true,
        &[
            &PredefinedMenuItem::undo(app, None)?,
            &PredefinedMenuItem::redo(app, None)?,
            &PredefinedMenuItem::separator(app)?,
            &PredefinedMenuItem::cut(app, None)?,
            &PredefinedMenuItem::copy(app, None)?,
            &PredefinedMenuItem::paste(app, None)?,
            &PredefinedMenuItem::select_all(app, None)?,
        ],
    )?;
    let server = Submenu::with_items(
        app,
        "Server",
        true,
        &[
            &items.run,
            &items.stop,
            &PredefinedMenuItem::separator(app)?,
            &details,
        ],
    )?;
    let [dashboard, meta, open_chrome, open_browser] = &items.running_views[..] else {
        unreachable!("four running views");
    };
    let view = Submenu::with_items(
        app,
        "View",
        true,
        &[
            &back,
            &forward,
            &PredefinedMenuItem::separator(app)?,
            dashboard,
            meta,
            &reload,
            &PredefinedMenuItem::separator(app)?,
            &actual_size,
            &zoom_in,
            &zoom_out,
            &PredefinedMenuItem::separator(app)?,
            open_chrome,
            open_browser,
        ],
    )?;
    let window = Submenu::with_items(
        app,
        "Window",
        true,
        &[
            &PredefinedMenuItem::minimize(app, None)?,
            &PredefinedMenuItem::close_window(app, None)?,
            &PredefinedMenuItem::separator(app)?,
            &show_main,
        ],
    )?;
    let menu = Menu::with_items(app, &[&app_menu, &edit, &server, &view, &window])?;
    Ok((menu, items, [back, forward], ZoomItems { actual_size }))
}

/// The configuration chosen at startup: the developer override if any
/// variable is set, otherwise the saved file.
struct StartupConfig {
    launch: Option<LaunchConfig>,
    config: Option<Config>,
    source: ConfigSource,
    problem: Option<String>,
}

fn startup_config(store: Option<&ConfigStore>) -> StartupConfig {
    let env = |name: &str| std::env::var_os(name);
    if dev_settings_present(env) {
        return match dev_launch_config(env) {
            Ok(launch) => StartupConfig {
                launch: Some(launch),
                config: None,
                source: ConfigSource::Environment,
                problem: None,
            },
            // An invalid override still owns this session: Settings saves
            // only write the file, and the error stays visible.
            Err(problem) => StartupConfig {
                launch: None,
                config: None,
                source: ConfigSource::Environment,
                problem: Some(format!("developer settings: {problem}")),
            },
        };
    }
    let none = |problem: Option<String>| StartupConfig {
        launch: None,
        config: None,
        source: ConfigSource::None,
        problem,
    };
    let Some(store) = store else {
        return none(Some(
            "the app configuration directory is unavailable".into(),
        ));
    };
    match load_saved(store) {
        (Some(config), None) => StartupConfig {
            launch: Some(settings::launch_config(&config)),
            config: Some(config),
            source: ConfigSource::File,
            problem: None,
        },
        (config, problem) => StartupConfig {
            config,
            ..none(problem)
        },
    }
}

/// The status page state for a profile name that cannot be used.
const BAD_PROFILE_PAGE: &str = "bad_profile";

/// Nothing is configured, and nothing is read, for an invalid profile.
fn invalid_profile_startup() -> StartupConfig {
    StartupConfig {
        launch: None,
        config: None,
        source: ConfigSource::None,
        problem: Some(
            "the profile name given with --profile or LRH_CONSOLE_PROFILE \
             cannot be used"
                .into(),
        ),
    }
}

/// The saved file's configuration, and why it cannot be used if it cannot.
/// A file that parses but no longer validates returns both, so Settings can
/// show its values for repair.
fn load_saved(store: &ConfigStore) -> (Option<Config>, Option<String>) {
    match store.load() {
        Ok(None) => (None, None),
        Err(problem) => (None, Some(problem)),
        Ok(Some(config)) => {
            let problem = settings::validate(&config).err().map(|errors| {
                let detail = errors
                    .iter()
                    .map(|error| format!("{}: {}", error.field, error.message))
                    .collect::<Vec<_>>()
                    .join("; ");
                format!("the saved configuration is no longer valid ({detail})")
            });
            (Some(config), problem)
        }
    }
}

/// The native theme for an appearance; `None` follows the system.
fn native_theme(appearance: Appearance) -> Option<Theme> {
    match appearance {
        Appearance::Light => Some(Theme::Light),
        Appearance::Dark => Some(Theme::Dark),
        Appearance::System => None,
    }
}

/// Applies the appearance to every window. Bundled pages, and pages from a
/// server started with `--theme system`, follow it through
/// `prefers-color-scheme`, with no script or capability. A restart passes the
/// new `--theme`, so other browsers and a pinned server match too.
fn apply_appearance<R: Runtime>(app: &AppHandle<R>, appearance: Appearance) {
    app.set_theme(native_theme(appearance));
}

/// How long the main window must stay still before its frame is saved.
const WINDOW_SAVE_DELAY: Duration = Duration::from_millis(500);

/// A display's work area in logical (point) coordinates.
fn work_area(monitor: &tauri::Monitor) -> WindowFrame {
    let scale = monitor.scale_factor();
    let area = monitor.work_area();
    WindowFrame {
        x: f64::from(area.position.x) / scale,
        y: f64::from(area.position.y) / scale,
        width: f64::from(area.size.width) / scale,
        height: f64::from(area.size.height) / scale,
    }
}

/// Where the main window opens: its saved frame if still usable, otherwise
/// the default on the primary display.
fn initial_main_frame<R: Runtime>(
    app: &AppHandle<R>,
    store: Option<&WindowStateStore>,
) -> WindowFrame {
    let displays: Vec<Display> = app
        .available_monitors()
        .unwrap_or_default()
        .iter()
        .map(display_of)
        .filter(|display| display.area.is_plausible())
        .collect();
    let primary = app
        .primary_monitor()
        .ok()
        .flatten()
        .map(|monitor| work_area(&monitor))
        .filter(WindowFrame::is_plausible)
        .or_else(|| displays.first().map(|display| display.area))
        .unwrap_or(WindowFrame {
            x: 0.0,
            y: 0.0,
            width: settings::DEFAULT_WINDOW_WIDTH / 0.9,
            height: settings::DEFAULT_WINDOW_HEIGHT / 0.9,
        });
    let saved = store.and_then(WindowStateStore::load);
    settings::place_window(saved.as_ref(), &displays, &primary)
}

fn display_of(monitor: &tauri::Monitor) -> Display {
    Display {
        name: monitor.name().cloned(),
        area: work_area(monitor),
    }
}

/// The main window's current content frame (inner position and size), or
/// None when it is minimized or full screen (those sizes must not be
/// remembered as its normal frame). Inner, not outer: on macOS the window
/// builder's position places the content area, so saving the outer corner
/// would move the window up by the title bar on every launch.
fn main_frame<R: Runtime>(window: &tauri::Window<R>) -> Option<WindowFrame> {
    if window.is_minimized().unwrap_or(false) || window.is_fullscreen().unwrap_or(false) {
        return None;
    }
    let scale = window.scale_factor().ok()?;
    let position = window.inner_position().ok()?.to_logical::<f64>(scale);
    let size = window.inner_size().ok()?.to_logical::<f64>(scale);
    Some(WindowFrame {
        x: position.x,
        y: position.y,
        width: size.width,
        height: size.height,
    })
}

fn same_frame(a: &WindowFrame, b: &WindowFrame) -> bool {
    (a.x - b.x).abs() < 1.0
        && (a.y - b.y).abs() < 1.0
        && (a.width - b.width).abs() < 1.0
        && (a.height - b.height).abs() < 1.0
}

/// Remembers where the main window is, once it has been still for
/// [`WINDOW_SAVE_DELAY`]. One saver thread at a time coalesces a drag's
/// events into a single write.
#[derive(Debug, Default)]
pub struct WindowSaver {
    state: Mutex<SaverState>,
    /// Held across "may this be saved?" and the write, and by Reset around
    /// clearing the file, so a save in progress can never outlive a Reset.
    /// Never held while waiting on the main thread.
    write: Mutex<()>,
    /// While Reset waits for macOS to finish leaving full screen, each
    /// main-window resize is reported here.
    resizes: Mutex<Option<Sender<()>>>,
}

#[derive(Debug, Default)]
struct SaverState {
    generation: u64,
    pending: bool,
    /// The frame Reset applied. Until the user moves the window off it,
    /// nothing is saved, so the next launch really uses the default.
    reset: Option<WindowFrame>,
    /// Reset is in progress: nothing is saved, whatever the frame (leaving
    /// full screen restores an old frame on the way).
    resetting: bool,
}

impl WindowSaver {
    /// Records a change; returns true if the caller should start a saver.
    fn changed(&self) -> bool {
        let mut state = lock(&self.state);
        state.generation += 1;
        !std::mem::replace(&mut state.pending, true)
    }

    fn generation(&self) -> u64 {
        lock(&self.state).generation
    }

    /// Ends the saver if nothing changed since `seen`, in one step, so a
    /// change arriving at that moment always waits its full delay: either
    /// this saver keeps waiting, or the change starts a new one.
    fn finish_if(&self, seen: u64) -> bool {
        let mut state = lock(&self.state);
        if state.generation != seen {
            return false;
        }
        state.pending = false;
        true
    }

    /// Starts (true) or ends (false) a Reset: cancels pending saves, holds
    /// all saving while it runs, and afterwards holds saving while the
    /// window sits on `frame`, the frame Reset applied.
    /// Starts a Reset unless one is already running (a second click is
    /// ignored rather than ending the first one's hold early).
    fn try_begin_reset(&self) -> bool {
        let mut state = lock(&self.state);
        if state.resetting {
            return false;
        }
        state.generation += 1;
        state.resetting = true;
        state.reset = None;
        true
    }

    fn resetting(&self, active: bool, frame: Option<WindowFrame>) {
        let mut state = lock(&self.state);
        state.generation += 1;
        state.resetting = active;
        state.reset = frame;
    }

    /// Whether `frame` should be saved: false while it is still the frame
    /// Reset applied; a frame the user chose clears that hold.
    #[cfg(test)]
    fn should_save(&self, frame: &WindowFrame) -> bool {
        self.should_save_since(frame, None)
    }

    /// Like `should_save`, but also false if anything happened (a newer
    /// move, or a Reset) since generation `seen`, when the frame was read:
    /// a save that stalled must not write a frame Reset has replaced.
    fn should_save_since(&self, frame: &WindowFrame, seen: Option<u64>) -> bool {
        let mut state = lock(&self.state);
        if state.resetting || seen.is_some_and(|seen| state.generation != seen) {
            return false;
        }
        match &state.reset {
            Some(reset) if same_frame(reset, frame) => false,
            Some(_) => {
                state.reset = None;
                true
            }
            None => true,
        }
    }
}

/// Saves `frame` with the display the window is on, unless Reset holds it.
fn save_frame<R: Runtime>(
    window: &tauri::Window<R>,
    saver: &WindowSaver,
    store: &WindowStateStore,
    frame: &WindowFrame,
    seen: Option<u64>,
) {
    // Ask for the display first: it can wait on the main thread, which must
    // never happen while holding the write lock (the main thread saves too).
    let display = window
        .current_monitor()
        .ok()
        .flatten()
        .map(|m| display_of(&m));
    let _write = lock(&saver.write);
    if saver.should_save_since(frame, seen) {
        if let Err(error) = store.save(&SavedWindow::on(*frame, display.as_ref())) {
            eprintln!("LRH Console: {error}");
        }
    }
}

/// Called on every main-window resize, before the save logic: wakes a Reset
/// waiting for full screen to finish exiting.
pub fn main_window_resized<R: Runtime>(window: &tauri::Window<R>) {
    if let Some(state) = window.try_state::<ShellState>() {
        if let Some(sender) = lock(&state.window_saver.resizes).as_ref() {
            let _ = sender.send(());
        }
    }
}

/// Called on every main-window move or resize: saves the frame once the
/// window has been still for a moment, so a drag writes the file once.
pub fn main_window_changed<R: Runtime>(window: &tauri::Window<R>) {
    let Some(state) = window.try_state::<ShellState>() else {
        return;
    };
    let Some(store) = state.window_state.clone() else {
        return;
    };
    if !state.window_saver.changed() {
        return;
    }
    let saver = Arc::clone(&state.window_saver);
    let window = window.clone();
    thread::spawn(move || {
        let seen = loop {
            let seen = saver.generation();
            thread::sleep(WINDOW_SAVE_DELAY);
            if saver.finish_if(seen) {
                break seen;
            }
        };
        if let Some(frame) = main_frame(&window) {
            save_frame(&window, &saver, &store, &frame, Some(seen));
        }
    });
}

/// Saves the main window's frame now (when it closes or the app quits).
pub fn save_main_window<R: Runtime>(window: &tauri::Window<R>) {
    let Some(state) = window.try_state::<ShellState>() else {
        return;
    };
    if let (Some(store), Some(frame)) = (&state.window_state, main_frame(window)) {
        save_frame(window, &state.window_saver, store, &frame, None);
    }
}

/// Sets up the shell: configuration, menu, windows, and the action worker.
pub fn setup<R: Runtime>(app: &AppHandle<R>) -> tauri::Result<()> {
    let env = |name: &str| std::env::var_os(name);
    let profile = Profile::select(std::env::args_os(), env);
    // Registered first: the window builders read it.
    app.manage(profile.clone());
    // A named profile's app files are its own; an invalid one has none.
    let config_dir = app
        .path()
        .app_config_dir()
        .ok()
        .and_then(|base| profile.app_dir(&base));
    let store = config_dir.as_deref().map(ConfigStore::in_dir);
    let window_state = config_dir.as_deref().map(WindowStateStore::in_dir);
    let mut startup = match profile {
        Profile::Invalid => invalid_profile_startup(),
        _ => startup_config(store.as_ref()),
    };
    if let Some(launch) = &mut startup.launch {
        profile.apply(launch, env);
    }
    if let Some(problem) = &startup.problem {
        eprintln!("LRH Console: {problem}");
    }
    let supervisor = Arc::new(Supervisor::unconfigured());
    if let Some(launch) = startup.launch.clone() {
        supervisor.set_config(launch);
    }
    let configured = supervisor.is_configured();
    if let Some(config) = &startup.config {
        apply_appearance(app, config.appearance);
    }
    let start_on_open = startup
        .config
        .as_ref()
        .is_none_or(|config| config.start_on_open);

    let chrome_available = browser::chrome_available();
    let zoom_store = config_dir.as_deref().map(ZoomStore::in_dir);
    let zoom = zoom_store.as_ref().map_or(1.0, ZoomStore::load);
    let (menu, items, history_items, zoom_items) = build_menu(app, chrome_available, zoom)?;
    app.set_menu(menu)?;
    app.manage(zoom_items);

    let links = Arc::new(LinkHandoff::default());
    if let Some(config) = &startup.config {
        links.set_browser(config.browser);
    }
    let policy = NavigationPolicy::default();
    let initial = match (&profile, configured, start_on_open) {
        (Profile::Invalid, ..) => status_url(BAD_PROFILE_PAGE, None),
        (_, false, _) => status_url("setup", None),
        (_, true, true) => status_url("starting", None),
        (_, true, false) => status_url("stopped", None),
    };
    let history = MainWindowHistory {
        pages: Arc::default(),
        items: Some(history_items),
    };
    let pages = Arc::clone(&history.pages);
    let cue = Arc::new(LoadingCue::default());
    let frame = initial_main_frame(app, window_state.as_ref());
    let main = build_main_window(
        app,
        policy.clone(),
        Arc::clone(&links),
        history,
        &initial,
        Arc::clone(&cue),
        frame,
    )?;
    // The remembered zoom; the webview keeps it across navigations.
    if zoom != 1.0 {
        let _ = main.set_zoom(zoom);
    }

    let (sender, receiver) = mpsc::channel();
    app.manage(ShellState {
        supervisor: Arc::clone(&supervisor),
        policy: policy.clone(),
        links,
        profile: profile.clone(),
        history: pages,
        store,
        config: Mutex::new(startup.config.clone()),
        source: Mutex::new(startup.source),
        problem: Mutex::new(startup.problem.clone()),
        chrome_available,
        actions: Mutex::new(sender),
        exiting: AtomicBool::new(false),
        confirming: RestartGuard::default(),
        cue,
        window_state,
        window_saver: Arc::default(),
        zoom: Mutex::new(zoom),
        zoom_store,
    });

    let worker_app = app.clone();
    thread::Builder::new()
        .name("lrh-console-actions".into())
        .spawn(move || {
            let mut last_shown: Option<(State, Option<u64>, bool)> = None;
            loop {
                let action = match receiver.recv_timeout(STATUS_POLL_INTERVAL) {
                    Ok(action) => Some(action),
                    Err(RecvTimeoutError::Timeout) => None,
                    Err(RecvTimeoutError::Disconnected) => return,
                };
                if let Some(action) = action {
                    // The confirmed restart is claimed (or dropped) here.
                    let release_guard = || {
                        if action == Action::Restart {
                            worker_app.state::<ShellState>().confirming.claimed();
                        }
                    };
                    if supervisor.is_shut_down() {
                        release_guard();
                        continue;
                    }
                    if action == Action::Start && supervisor.state() == State::Running {
                        // Already running: nothing to do, keep the current page.
                        continue;
                    }
                    items.apply(MenuEnablement::BUSY);
                    release_guard();
                    let transient = match action {
                        Action::Stop => State::Stopping,
                        Action::Start | Action::Restart => State::Starting,
                    };
                    // Drop the old origin before anything else can navigate.
                    policy.set_backend(None);
                    navigate_main(&worker_app, &status_url(state_name(transient), None));
                    let _ = match action {
                        Action::Start => supervisor.start().map(|_| ()),
                        Action::Restart => supervisor.restart().map(|_| ()),
                        Action::Stop => {
                            supervisor.stop();
                            Ok(())
                        }
                    };
                    last_shown = None;
                }
                if supervisor.is_shut_down() {
                    continue;
                }
                let status = supervisor.status();
                let configured = supervisor.is_configured();
                let key = (
                    status.state,
                    status.handshake.as_ref().map(|h| h.generation),
                    configured,
                );
                if last_shown.as_ref() != Some(&key) {
                    last_shown = Some(key);
                    show_status(&worker_app, &policy, &items, &status, configured);
                }
            }
        })
        .expect("failed to spawn the LRH Console action worker");

    if configured && start_on_open {
        app.state::<ShellState>().request(Action::Start);
    }
    if !configured && profile != Profile::Invalid {
        // First run, or the saved configuration needs fixing.
        show_settings(app, SettingsSection::Settings);
    }
    Ok(())
}

fn state_name(state: State) -> &'static str {
    match state {
        State::Stopped => "stopped",
        State::Starting => "starting",
        State::Running => "running",
        State::Stopping => "stopping",
        State::Failed => "failed",
    }
}

/// Updates the policy, the main window, and the menu for `status`.
fn show_status<R: Runtime>(
    app: &AppHandle<R>,
    policy: &NavigationPolicy,
    items: &StateItems<R>,
    status: &Status,
    configured: bool,
) {
    let endpoint = match (status.state, &status.handshake) {
        (State::Running, Some(handshake)) => Url::parse(&handshake.url).ok(),
        _ => None,
    };
    // Allow the new origin before navigating to it; it was cleared earlier.
    policy.set_backend(endpoint.as_ref());
    navigate_main(app, &main_page(&profile_of(app), status, configured));
    items.apply(MenuEnablement::for_state(status.state, configured));
}

fn navigate_main<R: Runtime>(app: &AppHandle<R>, url: &Url) {
    if let Some(window) = app.get_webview_window(MAIN_WINDOW) {
        let _ = window.navigate(url.clone());
    }
}

/// Shows the "Stopping…" page while Quit shuts the backend down.
pub fn show_stopping<R: Runtime>(app: &AppHandle<R>) {
    navigate_main(app, &status_url("stopping", None));
}

/// Shows and focuses the main window (Dock reopen, Window menu).
pub fn show_main<R: Runtime>(app: &AppHandle<R>) {
    if let Some(window) = app.get_webview_window(MAIN_WINDOW) {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

/// The URL of a page on the running backend, if it runs.
fn backend_page(state: &ShellState, path: &str) -> Option<Url> {
    state
        .policy
        .backend()
        .and_then(|endpoint| endpoint.join(path).ok())
}

/// The current page of the main window, if it is the backend's.
fn current_backend_page<R: Runtime>(app: &AppHandle<R>, state: &ShellState) -> Option<Url> {
    let url = app.get_webview_window(MAIN_WINDOW)?.url().ok()?;
    let backend = state.policy.backend()?;
    (url.origin() == backend.origin()).then_some(url)
}

/// Asks before restarting, since a restart reloads the page; Cancel does
/// nothing. The dialog is a sheet on the main window, only one can be open
/// at a time, and the restart happens only if the server is still running
/// when the user answers. It runs without blocking the main thread.
fn confirm_restart<R: Runtime>(app: &AppHandle<R>) {
    use tauri_plugin_dialog::{DialogExt, MessageDialogButtons, MessageDialogKind};

    let state = app.state::<ShellState>();
    if !state.confirming.begin() {
        return;
    }
    let mut dialog = app
        .dialog()
        .message(RESTART_PROMPT)
        .title("Restart Server")
        .kind(MessageDialogKind::Warning)
        .buttons(MessageDialogButtons::OkCancelCustom(
            "Restart".to_string(),
            "Cancel".to_string(),
        ));
    if let Some(window) = app.get_webview_window(MAIN_WINDOW) {
        dialog = dialog.parent(&window);
    }
    let handle = app.clone();
    dialog.show(move |restart| {
        let state = handle.state::<ShellState>();
        let running = state.supervisor.state() == State::Running;
        if state.confirming.answered(restart, running) {
            state.request(Action::Restart);
        }
    });
}

/// Changes the main window's page zoom, updates the Actual Size label, and
/// remembers the level. A failed save only means it is not remembered.
fn set_zoom<R: Runtime>(app: &AppHandle<R>, change: impl FnOnce(f64) -> f64) {
    let state = app.state::<ShellState>();
    let level = {
        let mut zoom = lock(&state.zoom);
        *zoom = change(*zoom);
        *zoom
    };
    if let Some(window) = app.get_webview_window(MAIN_WINDOW) {
        let _ = window.set_zoom(level);
    }
    if let Some(items) = app.try_state::<ZoomItems<R>>() {
        let _ = items.actual_size.set_text(actual_size_label(level));
    }
    if let Some(store) = &state.zoom_store {
        let _ = store.save(level);
    }
}

/// Handles a menu event by ID.
pub fn handle_menu<R: Runtime>(app: &AppHandle<R>, id: &str) {
    let state = app.state::<ShellState>();
    match id {
        menu_id::SETTINGS | menu_id::DETAILS => {
            if let Some(section) = SettingsSection::for_menu(id) {
                show_settings(app, section);
            }
        }
        menu_id::QUIT => app.exit(0),
        menu_id::START_OR_RESTART => {
            let configured = state.supervisor.is_configured();
            let enablement = MenuEnablement::for_state(state.supervisor.state(), configured);
            match server_item_action(enablement) {
                Some(Action::Restart) => confirm_restart(app),
                Some(action) => state.request(action),
                None => {}
            }
        }
        menu_id::STOP => state.request(Action::Stop),
        menu_id::STATUSBOARD => {
            if let Some(url) = backend_page(&state, HOME_PAGE) {
                navigate_main(app, &url);
            }
        }
        menu_id::WORKSPACE => {
            if let Some(url) = backend_page(&state, "") {
                navigate_main(app, &url);
            }
        }
        menu_id::BACK | menu_id::FORWARD => {
            let back = history_direction(id) == Some(true);
            // The lock is released before navigating, which re-enters the
            // history through the navigation handler.
            let target = history_target(&mut lock(&state.history), &state.policy, back);
            if let Some(url) = target {
                navigate_main(app, &url);
            }
        }
        menu_id::ACTUAL_SIZE => set_zoom(app, |_| 1.0),
        menu_id::ZOOM_IN => set_zoom(app, |level| zoom_step(level, true)),
        menu_id::ZOOM_OUT => set_zoom(app, |level| zoom_step(level, false)),
        menu_id::RELOAD => {
            if let Some(window) = app.get_webview_window(MAIN_WINDOW) {
                if let Ok(url) = window.url() {
                    if state.policy.allows(&url) {
                        state.cue.expect_reload();
                        let _ = window.navigate(url);
                    }
                }
            }
        }
        menu_id::OPEN_CHROME | menu_id::OPEN_BROWSER => {
            let page =
                current_backend_page(app, &state).or_else(|| backend_page(&state, HOME_PAGE));
            if let Some(url) = page {
                let choice = if id == menu_id::OPEN_CHROME {
                    BrowserChoice::Chrome
                } else {
                    BrowserChoice::DefaultBrowser
                };
                state.links.open_requested(url, choice);
            }
        }
        menu_id::SHOW_MAIN => show_main(app),
        _ => {}
    }
}

// ---------------------------------------------------------------------------
// Settings window commands. Only the `settings` window is granted these
// (capabilities/settings-window.json); every argument is validated here.
// ---------------------------------------------------------------------------

/// What the Settings window shows about the configuration.
#[derive(Debug, Clone, Serialize)]
pub struct SettingsView {
    pub config: Option<Config>,
    pub source: ConfigSource,
    pub problem: Option<String>,
    /// Under the developer override only: why the saved file cannot be used.
    /// Kept apart from `problem`, which then describes the override.
    pub saved_problem: Option<String>,
    pub config_path: Option<String>,
    /// The profile name cannot be used, so there is nothing to read or save.
    pub bad_profile: bool,
}

/// The outcome of saving settings.
#[derive(Debug, Clone, Serialize)]
pub struct SaveOutcome {
    /// The backend must restart for the change to take effect.
    pub restart_required: bool,
    /// A backend was started because this was the first configuration.
    pub started: bool,
    /// The developer environment override is active, so the saved file
    /// takes effect only in a later session without those variables.
    pub env_override_active: bool,
}

/// What Server Details shows.
#[derive(Debug, Clone, Serialize)]
pub struct ServerDetails {
    pub state: &'static str,
    pub owned_pid: Option<u32>,
    pub endpoint: Option<String>,
    pub served_workspace: Option<serde_json::Value>,
    pub configured_workspace: Option<String>,
    /// Whether the configured and served workspaces are the same directory
    /// once symlinks are resolved; `None` if either cannot be resolved.
    pub same_workspace: Option<bool>,
    pub protocol_version: Option<u64>,
    pub backend: Option<serde_json::Value>,
    pub last_error_code: Option<String>,
    pub last_error_message: Option<String>,
    pub last_exit_code: Option<i32>,
    pub stderr_tail: String,
    pub chrome_available: bool,
    pub last_handoff: Option<serde_json::Value>,
}

/// Returns the saved configuration and where the running one came from.
///
/// Under the developer override the running session does not use the saved
/// file, so it is read here, for display only: the form then edits what is
/// saved instead of starting empty. Nothing about the session changes.
#[tauri::command]
pub fn get_settings(state: tauri::State<'_, ShellState>) -> SettingsView {
    let source = *lock(&state.source);
    let (config, saved_problem) = match (source, &state.store) {
        (ConfigSource::Environment, Some(store)) => load_saved(store),
        _ => (lock(&state.config).clone(), None),
    };
    SettingsView {
        config,
        source,
        problem: lock(&state.problem).clone(),
        saved_problem,
        config_path: state
            .store
            .as_ref()
            .map(|store| store.path().display().to_string()),
        bad_profile: state.profile == Profile::Invalid,
    }
}

/// Validates and saves the configuration. An invalid change is rejected and
/// the last working configuration stays in effect.
#[tauri::command]
pub fn save_settings<R: Runtime>(
    app: AppHandle<R>,
    state: tauri::State<'_, ShellState>,
    config: Config,
) -> Result<SaveOutcome, Vec<FieldError>> {
    let appearance = config.appearance;
    let outcome = save_config(&state, config)?;
    apply_appearance(&app, appearance);
    Ok(outcome)
}

/// Everything Save does apart from the native theme: writes the file and,
/// without a developer override, reconfigures the backend.
fn save_config(state: &ShellState, config: Config) -> Result<SaveOutcome, Vec<FieldError>> {
    let store = state.store.as_ref().ok_or_else(|| {
        let message = if state.profile == Profile::Invalid {
            "nothing can be saved: quit, then start LRH Console with a usable profile name"
        } else {
            "the app configuration directory is unavailable"
        };
        vec![FieldError {
            field: "file",
            message: message.into(),
        }]
    })?;
    store.save(&config)?;
    let previous = lock(&state.config).replace(config.clone());
    state.links.set_browser(config.browser);
    if *lock(&state.source) == ConfigSource::Environment {
        // The developer override stays in charge for this session.
        return Ok(SaveOutcome {
            restart_required: false,
            started: false,
            env_override_active: true,
        });
    }
    *lock(&state.source) = ConfigSource::File;
    *lock(&state.problem) = None;
    let was_configured = state.supervisor.is_configured();
    let mut launch = settings::launch_config(&config);
    state
        .profile
        .apply(&mut launch, |name| std::env::var_os(name));
    let launch_changed = settings::needs_restart(previous.as_ref(), &config)
        || state.supervisor.config().as_ref() != Some(&launch);
    state.supervisor.set_config(launch);
    let running = matches!(state.supervisor.state(), State::Running | State::Starting);
    // Only the first configuration starts the backend; a later change while
    // stopped waits for an explicit Start.
    let started = !was_configured && config.start_on_open;
    if started {
        state.request(Action::Start);
    }
    Ok(SaveOutcome {
        restart_required: running && launch_changed,
        started,
        env_override_active: false,
    })
}

/// Reports the owned backend's identity, endpoint, and diagnostics. It never
/// waits for an operation in flight, so the UI stays responsive during a
/// start or stop.
#[tauri::command]
pub fn get_server_details(state: tauri::State<'_, ShellState>) -> ServerDetails {
    let status = state.supervisor.status();
    let handshake = status.handshake.as_ref();
    let (owned_pid, stderr_tail) = state.supervisor.try_diagnostics().unwrap_or((
        None,
        "(an operation is in progress; refresh shortly)".into(),
    ));
    let configured = state.supervisor.config().map(|config| config.project_root);
    let served =
        handshake.and_then(|h| h.workspace.get("project_root")?.as_str().map(PathBuf::from));
    ServerDetails {
        state: state_name(status.state),
        owned_pid,
        endpoint: handshake.map(|h| h.url.clone()),
        served_workspace: handshake.map(|h| h.workspace.clone()),
        same_workspace: match (&configured, &served) {
            (Some(configured), Some(served)) => same_directory(configured, served),
            _ => None,
        },
        configured_workspace: configured.map(|path| path.display().to_string()),
        protocol_version: handshake.map(|h| h.protocol_version),
        backend: handshake.map(|h| h.backend.clone()),
        last_error_code: status.last_error.as_ref().map(failure_code),
        last_error_message: status
            .last_error
            .as_ref()
            .map(|error| error.message.clone()),
        last_exit_code: status.last_exit_code,
        stderr_tail,
        chrome_available: state.chrome_available,
        last_handoff: state.links.last().map(|result| match result {
            Ok(handoff) => serde_json::json!({"ok": true, "handoff": handoff}),
            Err(error) => serde_json::json!({"ok": false, "error": error}),
        }),
    }
}

/// True if `a` and `b` are the same directory once symlinks are resolved, or
/// `None` if either cannot be resolved.
pub fn same_directory(a: &std::path::Path, b: &std::path::Path) -> Option<bool> {
    Some(std::fs::canonicalize(a).ok()? == std::fs::canonicalize(b).ok()?)
}

/// How long Reset waits for the window to leave full screen.
const FULL_SCREEN_EXIT_WAIT: Duration = Duration::from_secs(4);
/// The exit is over once the window has not resized for this long.
const FULL_SCREEN_SETTLE: Duration = Duration::from_millis(400);

/// Forgets the main window's saved size and position and puts the window
/// back at the default frame on its current display. Settings only.
///
/// Runs off the main thread (`async`), so it can wait for macOS to finish
/// leaving full screen before it applies the frame; every step's error is
/// reported to Settings rather than claiming success.
#[tauri::command(async)]
pub fn reset_window_state<R: Runtime>(
    app: AppHandle<R>,
    state: tauri::State<'_, ShellState>,
) -> Result<(), String> {
    let saver = &state.window_saver;
    if !saver.try_begin_reset() {
        return Err("a reset is already in progress".into());
    }
    let result = reset_main_window(&app, saver, state.window_state.as_ref());
    match result {
        Ok(frame) => {
            saver.resetting(false, frame);
            Ok(())
        }
        Err(error) => {
            saver.resetting(false, None);
            Err(error)
        }
    }
}

/// Clears the saved state, under the saver's write lock.
fn clear_saved(saver: &WindowSaver, store: Option<&WindowStateStore>) -> Result<(), String> {
    let _write = lock(&saver.write);
    store.map_or(Ok(()), WindowStateStore::clear)
}

/// Leaves full screen and waits until macOS has finished: tao reports the
/// window as not full screen as soon as the exit is requested, before the
/// animation ends and AppKit restores the old frame, so this waits for the
/// resizes the exit produces to go quiet instead.
fn leave_full_screen<R: Runtime>(
    window: &WebviewWindow<R>,
    saver: &WindowSaver,
) -> Result<(), String> {
    let (sender, receiver) = mpsc::channel();
    *lock(&saver.resizes) = Some(sender);
    let result = (|| {
        window
            .set_fullscreen(false)
            .map_err(|error| format!("could not leave full screen: {error}"))?;
        let started = std::time::Instant::now();
        // The first resize marks the exit under way; then wait for quiet.
        receiver
            .recv_timeout(FULL_SCREEN_EXIT_WAIT)
            .map_err(|_| "the window did not leave full screen; try again".to_string())?;
        while receiver.recv_timeout(FULL_SCREEN_SETTLE).is_ok() {
            if started.elapsed() > FULL_SCREEN_EXIT_WAIT {
                return Err(
                    "the window did not settle after leaving full screen; try again".into(),
                );
            }
        }
        Ok(())
    })();
    *lock(&saver.resizes) = None;
    result
}

/// Clears the saved state and applies the default frame; returns the frame
/// applied (None when there is no main window or display to apply it to).
fn reset_main_window<R: Runtime>(
    app: &AppHandle<R>,
    saver: &WindowSaver,
    store: Option<&WindowStateStore>,
) -> Result<Option<WindowFrame>, String> {
    clear_saved(saver, store)?;
    let Some(window) = app.get_webview_window(MAIN_WINDOW) else {
        return Ok(None);
    };
    let failed = |step: &str, error: tauri::Error| format!("could not {step}: {error}");
    // AppKit ignores frame changes to a full-screen, zoomed, or minimized
    // window.
    if window
        .is_fullscreen()
        .map_err(|e| failed("check full screen", e))?
    {
        leave_full_screen(&window, saver)?;
    }
    window
        .unminimize()
        .map_err(|e| failed("restore the minimized window", e))?;
    if window
        .is_maximized()
        .map_err(|e| failed("check the window zoom", e))?
    {
        window
            .unmaximize()
            .map_err(|e| failed("unzoom the window", e))?;
    }
    let monitor = window
        .current_monitor()
        .ok()
        .flatten()
        .or_else(|| app.primary_monitor().ok().flatten());
    let Some(monitor) = monitor else {
        return Ok(None);
    };
    let frame = settings::default_window_frame(&work_area(&monitor));
    // set_position places the outer frame; offset it by the title bar so the
    // content lands where the builder would put it at launch.
    let scale = window
        .scale_factor()
        .map_err(|e| failed("read the scale", e))?;
    let inner = window
        .inner_position()
        .map_err(|e| failed("read the window position", e))?
        .to_logical::<f64>(scale);
    let outer = window
        .outer_position()
        .map_err(|e| failed("read the window position", e))?
        .to_logical::<f64>(scale);
    window
        .set_size(tauri::LogicalSize::new(frame.width, frame.height))
        .map_err(|e| failed("resize the window", e))?;
    window
        .set_position(tauri::LogicalPosition::new(
            frame.x - (inner.x - outer.x),
            frame.y - (inner.y - outer.y),
        ))
        .map_err(|e| failed("move the window", e))?;
    // A save that slipped in before Reset began must not survive it.
    clear_saved(saver, store)?;
    Ok(Some(frame))
}

/// Restarts the owned backend (for example after a workspace change).
#[tauri::command]
pub fn restart_server(state: tauri::State<'_, ShellState>) {
    state.request(Action::Restart);
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::supervisor::SupervisorError;
    use std::collections::HashMap;

    fn url(text: &str) -> Url {
        Url::parse(text).unwrap()
    }

    fn frame(x: f64, y: f64, width: f64, height: f64) -> WindowFrame {
        WindowFrame {
            x,
            y,
            width,
            height,
        }
    }

    #[test]
    fn a_drag_starts_one_saver_and_coalesces_its_events() {
        let saver = WindowSaver::default();
        assert!(saver.changed(), "the first event starts a saver");
        let seen = saver.generation();
        assert!(!saver.changed(), "later events reuse it");
        assert!(
            !saver.finish_if(seen),
            "a change since the saver looked keeps it waiting"
        );
        let seen = saver.generation();
        assert!(saver.finish_if(seen), "a quiet interval ends it");
        assert!(
            saver.changed(),
            "after the save, a new event starts another"
        );
    }

    #[test]
    fn a_stalled_save_never_writes_a_frame_reset_replaced() {
        let saver = WindowSaver::default();
        saver.changed();
        let seen = saver.generation();
        let before_reset = frame(10.0, 20.0, 900.0, 700.0);
        // Reset runs to completion while that save is stalled.
        assert!(saver.try_begin_reset());
        saver.resetting(false, Some(frame(510.0, 200.0, 1540.0, 1064.0)));
        assert!(
            !saver.should_save_since(&before_reset, Some(seen)),
            "the frame read before Reset must not be saved after it"
        );
        assert!(saver.should_save_since(&before_reset, Some(saver.generation())));
    }

    #[test]
    fn a_second_reset_is_refused_while_one_runs() {
        let saver = WindowSaver::default();
        assert!(saver.try_begin_reset());
        assert!(
            !saver.try_begin_reset(),
            "a second click must not end the first reset's hold early"
        );
        saver.resetting(false, None);
        assert!(
            saver.try_begin_reset(),
            "after it finishes, Reset works again"
        );
    }

    #[test]
    fn nothing_is_saved_while_a_reset_runs() {
        let saver = WindowSaver::default();
        saver.resetting(true, None);
        assert!(
            !saver.should_save(&frame(10.0, 20.0, 900.0, 700.0)),
            "leaving full screen restores an old frame; it must not be saved"
        );
        saver.resetting(false, None);
        assert!(saver.should_save(&frame(10.0, 20.0, 900.0, 700.0)));
    }

    #[test]
    fn nothing_is_saved_while_the_window_sits_on_the_reset_frame() {
        let saver = WindowSaver::default();
        let default = frame(510.0, 200.0, 1540.0, 1064.0);
        assert!(saver.should_save(&default), "no reset: save");
        saver.resetting(false, Some(default));
        assert!(
            !saver.should_save(&frame(510.4, 200.2, 1540.0, 1064.0)),
            "the reset frame (within a point) is not saved, so the next launch uses the default"
        );
        let moved = frame(600.0, 250.0, 1540.0, 1064.0);
        assert!(saver.should_save(&moved), "a frame the user chose is saved");
        assert!(
            saver.should_save(&default),
            "and the hold is gone after that"
        );
    }

    #[test]
    fn a_loading_cue_lasts_from_navigation_to_finish() {
        let cue = LoadingCue::default();
        let token = cue.begin(&url("http://127.0.0.1:5/meta"), None).unwrap();
        assert!(cue.is_current(token));
        assert!(cue.end());
        assert!(!cue.is_current(token), "a finished load hides the cue");
        assert!(!cue.end(), "nothing is in progress any more");
    }

    #[test]
    fn a_newer_navigation_supersedes_an_older_one() {
        let cue = LoadingCue::default();
        let first = cue.begin(&url("http://127.0.0.1:5/meta"), None).unwrap();
        let second = cue.begin(&url("http://127.0.0.1:5/"), None).unwrap();
        assert!(!cue.is_current(first), "the old timer never shows the cue");
        assert!(cue.is_current(second));
        assert!(
            !cue.end_if(first),
            "an old timer giving up never cancels the newer navigation"
        );
        assert!(cue.is_current(second));
        assert!(cue.end_if(second));
        assert!(!cue.is_current(second));
    }

    #[test]
    fn the_next_navigation_ends_a_showing_cue_even_an_in_page_jump() {
        let cue = LoadingCue::default();
        let live = url("http://127.0.0.1:5/meta");
        let (ended, slow) = cue.navigate(&url("http://127.0.0.1:5/"), Some(&live));
        assert!(!ended, "nothing was in progress");
        let slow = slow.unwrap();
        let (ended, jump) = cue.navigate(&url("http://127.0.0.1:5/meta#x"), Some(&live));
        assert!(ended, "the slow load's cue is cleared");
        assert_eq!(jump, None, "an in-page jump starts no cue");
        assert!(!cue.is_current(slow));
    }

    #[test]
    fn reloading_a_url_with_a_fragment_is_a_real_load() {
        let cue = LoadingCue::default();
        let live = url("http://127.0.0.1:5/meta#band-blocked");
        assert_eq!(
            cue.begin(&live, Some(&live)),
            None,
            "a plain jump is in-page"
        );
        cue.expect_reload();
        assert!(
            cue.begin(&live, Some(&live)).is_some(),
            "View > Reload loads"
        );
        assert_eq!(
            cue.begin(&live, Some(&live)),
            None,
            "the reload mark applies to one navigation only"
        );
    }

    #[test]
    fn dropping_a_fragment_is_a_real_load() {
        // HTML treats a same-document navigation as one only when the new URL
        // has a fragment; /meta#x to /meta reloads, and reports Finished.
        let cue = LoadingCue::default();
        let live = url("http://127.0.0.1:5/meta#lrh-content");
        assert!(cue
            .begin(&url("http://127.0.0.1:5/meta"), Some(&live))
            .is_some());
    }

    #[test]
    fn a_failed_or_downloaded_load_can_end_without_a_page() {
        let cue = LoadingCue::default();
        let token = cue
            .begin(&url("http://127.0.0.1:5/workbench?download=1"), None)
            .unwrap();
        assert!(cue.end());
        assert!(!cue.is_current(token));
    }

    #[test]
    fn a_jump_within_the_page_showing_never_starts_the_cue() {
        let cue = LoadingCue::default();
        let live = url("http://127.0.0.1:5/meta");
        assert_eq!(
            cue.begin(&url("http://127.0.0.1:5/meta#band-blocked"), Some(&live)),
            None
        );
        // The map's card selection rewrites the query with replaceState; the
        // live URL follows it, so a skip link afterwards is still in-page.
        let selected = url("http://127.0.0.1:5/map?item=WI-A");
        assert_eq!(
            cue.begin(
                &url("http://127.0.0.1:5/map?item=WI-A#lrh-content"),
                Some(&selected)
            ),
            None
        );
        assert!(
            cue.begin(&url("http://127.0.0.1:5/meta?tab=table"), Some(&live))
                .is_some(),
            "a new query is a real load"
        );
        assert!(
            cue.begin(&url("http://127.0.0.1:5/#top"), Some(&live))
                .is_some(),
            "another page"
        );
        assert!(
            cue.begin(&url("http://127.0.0.1:5/meta#x"), None).is_some(),
            "without a live page, a fragment link is treated as a load"
        );
    }

    fn env_of(pairs: &[(&str, &str)]) -> impl Fn(&str) -> Option<OsString> {
        let map: HashMap<String, OsString> = pairs
            .iter()
            .map(|(key, value)| (key.to_string(), OsString::from(value)))
            .collect();
        move |name| map.get(name).cloned()
    }

    #[test]
    fn dev_settings_need_an_absolute_program_and_workspace() {
        assert!(!dev_settings_present(env_of(&[])));
        assert!(dev_settings_present(env_of(&[(ENV_WORKSPACE, "/w")])));
        assert!(dev_launch_config(env_of(&[])).is_err());
        assert!(dev_launch_config(env_of(&[(ENV_WORKSPACE, "/w")])).is_err());
        assert!(
            dev_launch_config(env_of(&[(ENV_EXECUTABLE, "lrh"), (ENV_WORKSPACE, "/w")])).is_err(),
            "a bare name would need a PATH lookup"
        );
        assert!(
            dev_launch_config(env_of(&[(ENV_EXECUTABLE, "/x/lrh"), (ENV_WORKSPACE, "w")])).is_err()
        );
        assert!(dev_launch_config(env_of(&[
            (ENV_EXECUTABLE, "/x/lrh"),
            (ENV_PYTHON, "/x/python"),
            (ENV_WORKSPACE, "/w"),
        ]))
        .is_err());
        assert!(
            dev_launch_config(env_of(&[
                (ENV_PYTHON, "/x/python"),
                (ENV_PYTHONPATH, "/repo/src:src"),
                (ENV_WORKSPACE, "/w"),
            ]))
            .is_err(),
            "a relative PYTHONPATH entry must be refused"
        );
    }

    #[test]
    fn dev_settings_build_the_executable_and_python_forms() {
        let config =
            dev_launch_config(env_of(&[(ENV_EXECUTABLE, "/x/lrh"), (ENV_WORKSPACE, "/w")]))
                .unwrap();
        assert_eq!(config.program, PathBuf::from("/x/lrh"));
        assert!(config.program_args.is_empty());
        assert_eq!(config.serve_args, vec![OsString::from("--interactive")]);

        let config = dev_launch_config(env_of(&[
            (ENV_PYTHON, "/x/python"),
            (ENV_PYTHONPATH, "/repo/src"),
            (ENV_WORKSPACE, "/w"),
        ]))
        .unwrap();
        assert_eq!(
            config.program_args,
            vec![OsString::from("-m"), "lrh.cli.main".into()]
        );
        assert_eq!(config.env, vec![("PYTHONPATH".into(), "/repo/src".into())]);
        assert_eq!(config.project_root, PathBuf::from("/w"));
    }

    #[test]
    fn status_urls_are_bundled_and_carry_only_state_and_a_machine_code() {
        let url = status_url("failed", Some("startup_timeout"));
        assert!(is_bundled(&url));
        assert_eq!(url.query(), Some("state=failed&code=startup_timeout"));
        let url = status_url("failed", Some("/Users/me/secret path"));
        assert_eq!(url.query(), Some("state=failed"), "non-codes are dropped");
    }

    fn page(path: &str) -> Url {
        Url::parse(&format!("http://127.0.0.1:50543{path}")).unwrap()
    }

    #[test]
    fn history_goes_back_and_forward_over_backend_pages() {
        let backend = page("/");
        let mut history = PageHistory::default();
        assert!(!history.can_go_back(Some(&backend)));
        for path in ["/", "/health", "/meta"] {
            history.visited(&page(path), Some(&backend));
        }
        assert!(history.can_go_back(Some(&backend)));
        assert!(!history.can_go_forward(Some(&backend)));

        assert_eq!(history.go_back(Some(&backend)), Some(page("/health")));
        history.visited(&page("/health"), Some(&backend));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));
        history.visited(&page("/"), Some(&backend));
        assert!(!history.can_go_back(Some(&backend)));
        assert_eq!(history.go_back(Some(&backend)), None);

        assert_eq!(history.go_forward(Some(&backend)), Some(page("/health")));
        history.visited(&page("/health"), Some(&backend));
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/meta")));
        assert!(!history.can_go_forward(Some(&backend)));
    }

    #[test]
    fn a_new_page_clears_forward_and_a_reload_changes_nothing() {
        let backend = page("/");
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        history.visited(&page("/health"), Some(&backend));
        history.go_back(Some(&backend));
        history.visited(&page("/"), Some(&backend));
        assert!(history.can_go_forward(Some(&backend)));

        history.visited(&page("/"), Some(&backend));
        assert!(
            history.can_go_forward(Some(&backend)),
            "a reload keeps Forward"
        );
        history.visited(&page("/meta"), Some(&backend));
        assert!(!history.can_go_forward(Some(&backend)));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));
    }

    #[test]
    fn history_never_holds_status_pages_or_another_origin() {
        let backend = page("/");
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        history.visited(&status_url("starting", None), Some(&backend));
        history.visited(&page("/health"), None);
        let other = Url::parse("http://127.0.0.1:60000/meta").unwrap();
        history.visited(&other, Some(&backend));
        assert!(
            !history.can_go_back(Some(&backend)),
            "nothing else was recorded"
        );
    }

    #[test]
    fn a_restarted_backend_starts_a_fresh_history() {
        let old = page("/");
        let new = Url::parse("http://127.0.0.1:60000/").unwrap();
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&old));
        history.visited(&page("/health"), Some(&old));

        // Stopped: nothing to go back to, and the old pages are dropped.
        assert!(!history.can_go_back(None));
        assert_eq!(history.go_back(None), None);
        assert!(!history.can_go_back(Some(&old)));

        history.visited(&page("/"), Some(&old));
        history.visited(&page("/health"), Some(&old));
        assert!(
            !history.can_go_back(Some(&new)),
            "the new origin has no history"
        );
        assert_eq!(history.go_back(Some(&new)), None);
        history.visited(&new, Some(&new));
        history.visited(&new.join("meta").unwrap(), Some(&new));
        assert_eq!(history.go_back(Some(&new)), Some(new.clone()));
    }

    #[test]
    fn the_webviews_own_back_and_rapid_moves_stay_consistent() {
        let backend = page("/");
        let mut history = PageHistory::default();
        for path in ["/", "/health", "/meta"] {
            history.visited(&page(path), Some(&backend));
        }
        // The Delete key: the webview goes back without the menu.
        history.visited(&page("/health"), Some(&backend));
        assert!(history.can_go_forward(Some(&backend)));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));

        // Back twice before either navigation is seen, then both arrive.
        history.visited(&page("/"), Some(&backend));
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/health")));
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/meta")));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/health")));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));
        history.visited(&page("/health"), Some(&backend));
        history.visited(&page("/"), Some(&backend));
        assert!(!history.can_go_back(Some(&backend)));
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/health")));
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/meta")));
    }

    #[test]
    fn a_status_page_ends_the_history_even_on_the_same_port() {
        let backend = page("/");
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        history.visited(&page("/health"), Some(&backend));
        // A restart that reuses the port still shows "Starting…" first.
        history.visited(&status_url("starting", None), None);
        history.visited(&page("/"), Some(&backend));
        assert!(!history.can_go_back(Some(&backend)));
    }

    #[test]
    fn in_page_anchor_links_are_not_pages() {
        let backend = page("/");
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        history.visited(&page("/health"), Some(&backend));
        for anchor in ["/health#a", "/health#b", "/health#a"] {
            history.visited(&page(anchor), Some(&backend));
        }
        assert!(!history.can_go_forward(Some(&backend)));
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));
        assert!(!history.can_go_back(Some(&backend)));
    }

    #[test]
    fn a_navigation_that_becomes_a_download_is_undone() {
        let backend = page("/");
        let mut history = PageHistory::default();
        for path in ["/", "/health", "/meta"] {
            history.visited(&page(path), Some(&backend));
        }
        history.go_back(Some(&backend));
        history.visited(&page("/health"), Some(&backend));
        let download = page("/workbench/prompt?work_item=WI-1&download=1");
        history.visited(&download, Some(&backend));
        history.download_started(&download);
        assert!(
            history.can_go_forward(Some(&backend)),
            "Forward is restored"
        );
        assert_eq!(history.go_back(Some(&backend)), Some(page("/")));

        // A download of a page that was never recorded changes nothing.
        history.download_started(&download);
        assert_eq!(history.go_forward(Some(&backend)), Some(page("/health")));
    }

    #[test]
    fn a_download_after_a_reload_or_a_move_restores_only_what_it_should() {
        let backend = page("/");
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        let download = page("/p?download=1");
        history.visited(&download, Some(&backend));
        history.visited(&download, Some(&backend)); // a reload keeps the snapshot
        history.download_started(&download);
        assert!(
            !history.can_go_back(Some(&backend)),
            "back to just the first page"
        );

        history.visited(&page("/health"), Some(&backend));
        history.go_back(Some(&backend));
        history.download_started(&page("/"));
        assert!(
            history.can_go_forward(Some(&backend)),
            "a move is never undone"
        );
    }

    #[test]
    fn menu_items_map_to_history_directions() {
        assert_eq!(history_direction(menu_id::BACK), Some(true));
        assert_eq!(history_direction(menu_id::FORWARD), Some(false));
        assert_eq!(history_direction(menu_id::RELOAD), None);
    }

    #[test]
    fn history_moves_only_to_pages_the_current_policy_allows() {
        let backend = page("/");
        let policy = NavigationPolicy::default();
        policy.set_backend(Some(&backend));
        let mut history = PageHistory::default();
        history.visited(&page("/"), Some(&backend));
        history.visited(&page("/health"), Some(&backend));

        assert_eq!(history_target(&mut history, &policy, true), Some(page("/")));
        assert_eq!(
            history_target(&mut history, &policy, false),
            Some(page("/health"))
        );

        // A restarted backend on another port: the history no longer belongs
        // to the running backend, so it is dropped. (The policy re-check in
        // `history_target` is defense in depth; a page on the history's own
        // origin always passes it.)
        let new = Url::parse("http://127.0.0.1:60000/").unwrap();
        policy.set_backend(Some(&new));
        assert_eq!(history_target(&mut history, &policy, true), None);
        policy.set_backend(Some(&backend));
        assert_eq!(
            history_target(&mut history, &policy, true),
            None,
            "they are gone"
        );

        // Stopped: nothing is allowed.
        history.visited(&page("/"), Some(&backend));
        history.visited(&page("/health"), Some(&backend));
        policy.set_backend(None);
        assert_eq!(history_target(&mut history, &policy, true), None);
    }

    #[test]
    fn history_is_bounded() {
        let backend = page("/");
        let mut history = PageHistory::default();
        for index in 0..(PageHistory::LIMIT + 10) {
            history.visited(&page(&format!("/p{index}")), Some(&backend));
        }
        let mut steps = 0;
        while history.go_back(Some(&backend)).is_some() {
            steps += 1;
        }
        assert_eq!(steps, PageHistory::LIMIT);
    }

    #[test]
    fn settings_and_server_details_show_their_own_section() {
        assert_eq!(
            SettingsSection::for_menu(menu_id::SETTINGS),
            Some(SettingsSection::Settings)
        );
        assert_eq!(
            SettingsSection::for_menu(menu_id::DETAILS),
            Some(SettingsSection::Details)
        );
        assert_eq!(SettingsSection::for_menu(menu_id::RELOAD), None);
        assert_eq!(
            SettingsSection::Details.show_script(),
            r#"window.lrhShowSection && window.lrhShowSection("details");"#
        );
    }

    #[test]
    fn only_the_backend_history_paths_are_history_requests() {
        let policy = NavigationPolicy::default();
        let back = Url::parse("http://127.0.0.1:49152/desktop/back").unwrap();
        assert_eq!(policy.history_request(&back), None, "no backend yet");

        policy.set_backend(Some(&Url::parse("http://127.0.0.1:49152/").unwrap()));
        assert_eq!(policy.history_request(&back), Some(true));
        assert_eq!(
            policy.history_request(&Url::parse("http://127.0.0.1:49152/desktop/forward").unwrap()),
            Some(false)
        );
        for other in [
            "http://127.0.0.1:49153/desktop/back",
            "http://127.0.0.1:49152/desktop/backx",
            "http://127.0.0.1:49152/desktop",
            "http://127.0.0.1:49152/meta",
            "https://example.com/desktop/back",
        ] {
            assert_eq!(
                policy.history_request(&Url::parse(other).unwrap()),
                None,
                "{other}"
            );
        }
    }

    #[test]
    fn the_page_buttons_are_marked_and_greyed_out_by_native_scripts() {
        assert!(IN_APP_SCRIPT.contains("classList.add('lrh-in-app')"));
        let script = history_buttons_script(true, false);
        assert!(script.ends_with("({back: true, forward: false});"));
        assert!(script.contains("[data-lrh-history=\"' + name + '\"]"));
        assert!(script.contains("'aria-disabled'"));
        assert!(history_buttons_script(false, true).ends_with("({back: false, forward: true});"));
    }

    #[test]
    fn only_the_backend_settings_path_is_a_settings_request() {
        let policy = NavigationPolicy::default();
        let settings = Url::parse("http://127.0.0.1:49152/settings").unwrap();
        assert!(!policy.is_settings_request(&settings), "no backend yet");

        policy.set_backend(Some(&Url::parse("http://127.0.0.1:49152/").unwrap()));
        assert!(policy.is_settings_request(&settings));
        assert!(policy.is_settings_request(
            &Url::parse("http://127.0.0.1:49152/settings?from=gear").unwrap()
        ));
        for other in [
            "http://127.0.0.1:49153/settings",
            "http://127.0.0.1:49152/settings/x",
            "http://127.0.0.1:49152/settingsx",
            "http://127.0.0.1:49152/meta",
            "https://example.com/settings",
        ] {
            assert!(
                !policy.is_settings_request(&Url::parse(other).unwrap()),
                "{other}"
            );
        }
    }

    #[test]
    fn appearance_maps_to_the_native_theme() {
        assert_eq!(native_theme(Appearance::Light), Some(Theme::Light));
        assert_eq!(native_theme(Appearance::Dark), Some(Theme::Dark));
        assert_eq!(native_theme(Appearance::System), None);
    }

    /// A temporary directory holding a saved-config store and the program and
    /// workspace a valid configuration names.
    #[cfg(unix)]
    struct SettingsFixture {
        root: PathBuf,
        store: ConfigStore,
        profile: Profile,
    }

    #[cfg(unix)]
    impl SettingsFixture {
        fn new(name: &str) -> Self {
            use std::os::unix::fs::PermissionsExt;
            let root = std::env::temp_dir().join(format!(
                "lrh-console-override-{name}-{}-{:?}",
                std::process::id(),
                std::thread::current().id()
            ));
            // A run that panicked may have left this behind.
            let _ = std::fs::remove_dir_all(&root);
            std::fs::create_dir_all(root.join("workspace/project/focus")).unwrap();
            std::fs::create_dir_all(root.join("workspace/project/work_items")).unwrap();
            let program = root.join("lrh");
            std::fs::write(&program, "#!/bin/sh\n").unwrap();
            std::fs::set_permissions(&program, std::fs::Permissions::from_mode(0o755)).unwrap();
            let store = ConfigStore::in_dir(&root.join("config"));
            SettingsFixture {
                root,
                store,
                profile: Profile::Default,
            }
        }

        fn config(&self, browser: BrowserChoice) -> Config {
            Config {
                launch: settings::LaunchSpec::Executable {
                    path: self.root.join("lrh"),
                },
                workspace: self.root.join("workspace"),
                browser,
                start_on_open: false,
                appearance: Appearance::System,
            }
        }

        /// A mock app whose shell state uses this store and came from `source`.
        fn app(
            &self,
            source: ConfigSource,
            config: Option<Config>,
            problem: Option<&str>,
        ) -> tauri::App<tauri::test::MockRuntime> {
            let app = tauri::test::mock_app();
            let (sender, _receiver) = mpsc::channel();
            app.manage(ShellState {
                supervisor: Arc::new(Supervisor::unconfigured()),
                policy: NavigationPolicy::default(),
                links: Arc::default(),
                profile: self.profile.clone(),
                history: Arc::default(),
                store: Some(self.store.clone()),
                config: Mutex::new(config),
                source: Mutex::new(source),
                problem: Mutex::new(problem.map(String::from)),
                chrome_available: false,
                actions: Mutex::new(sender),
                exiting: AtomicBool::new(false),
                zoom: Mutex::new(1.0),
                zoom_store: None,
                confirming: RestartGuard::default(),
                cue: Arc::default(),
                window_state: None,
                window_saver: Arc::default(),
            });
            app
        }
    }

    #[cfg(unix)]
    impl Drop for SettingsFixture {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.root);
        }
    }

    #[cfg(unix)]
    #[test]
    fn save_keeps_the_backend_under_the_profile() {
        let fixture = SettingsFixture::new("profile-save");
        let app = fixture.app(ConfigSource::None, None, None);
        let saved = || {
            let config = fixture.config(BrowserChoice::DefaultBrowser);
            save_config(&app.state(), config).unwrap();
            app.state::<ShellState>().supervisor.config().unwrap()
        };

        let launch = saved();

        assert_eq!(launch.env_remove, vec![OsString::from("LRH_PROFILE")]);
        assert!(launch.env.is_empty());
    }

    #[cfg(unix)]
    #[test]
    fn save_under_a_named_profile_names_it_to_the_backend() {
        let mut fixture = SettingsFixture::new("named-save");
        fixture.profile = Profile::Named("work".into());
        let app = fixture.app(ConfigSource::None, None, None);

        save_config(&app.state(), fixture.config(BrowserChoice::DefaultBrowser)).unwrap();

        let launch = app.state::<ShellState>().supervisor.config().unwrap();
        assert!(launch.env.contains(&("LRH_PROFILE".into(), "work".into())));
        assert!(launch.env.iter().any(|(key, _)| key == "LRH_CONFIG"));
    }

    #[cfg(unix)]
    #[test]
    fn under_an_override_settings_shows_the_saved_file() {
        let fixture = SettingsFixture::new("shows");
        let saved = fixture.config(BrowserChoice::DefaultBrowser);
        fixture.store.save(&saved).unwrap();
        let app = fixture.app(ConfigSource::Environment, None, None);

        let view = get_settings(app.state());

        assert_eq!(view.config, Some(saved));
        assert_eq!(view.source, ConfigSource::Environment);
        assert_eq!(view.saved_problem, None);
        assert_eq!(view.problem, None);
        // Reading for display does not hand the file to the session.
        let state = app.state::<ShellState>();
        assert_eq!(*lock(&state.config), None);
        assert_eq!(*lock(&state.source), ConfigSource::Environment);
        assert!(!state.supervisor.is_configured());
    }

    #[cfg(unix)]
    #[test]
    fn under_an_override_a_missing_saved_file_is_not_a_problem() {
        let fixture = SettingsFixture::new("missing");
        let app = fixture.app(ConfigSource::Environment, None, None);

        let view = get_settings(app.state());

        assert_eq!(view.config, None);
        assert_eq!(view.saved_problem, None);
    }

    #[cfg(unix)]
    #[test]
    fn a_bad_saved_file_is_reported_apart_from_a_bad_override() {
        let fixture = SettingsFixture::new("both-bad");
        std::fs::create_dir_all(fixture.store.path().parent().unwrap()).unwrap();
        std::fs::write(fixture.store.path(), "not json").unwrap();
        let app = fixture.app(
            ConfigSource::Environment,
            None,
            Some("developer settings: bad override"),
        );

        let view = get_settings(app.state());

        assert_eq!(
            view.problem.as_deref(),
            Some("developer settings: bad override")
        );
        assert_eq!(view.config, None);
        let saved_problem = view.saved_problem.unwrap();
        assert!(
            saved_problem.contains("is not valid configuration"),
            "{saved_problem}"
        );

        // Save is still possible and replaces the unreadable file.
        let replacement = fixture.config(BrowserChoice::Chrome);
        save_config(&app.state(), replacement.clone()).unwrap();
        assert_eq!(fixture.store.load(), Ok(Some(replacement)));
        assert_eq!(get_settings(app.state()).saved_problem, None);
    }

    #[cfg(unix)]
    #[test]
    fn under_an_override_an_outdated_saved_file_keeps_its_values() {
        let fixture = SettingsFixture::new("outdated");
        let saved = fixture.config(BrowserChoice::Chrome);
        fixture.store.save(&saved).unwrap();
        std::fs::remove_file(fixture.root.join("lrh")).unwrap();
        let app = fixture.app(ConfigSource::Environment, None, None);

        let view = get_settings(app.state());

        assert_eq!(view.config, Some(saved));
        let saved_problem = view.saved_problem.unwrap();
        assert!(saved_problem.contains("launch.path"), "{saved_problem}");
        assert_eq!(view.problem, None);
    }

    #[cfg(unix)]
    #[test]
    fn save_under_an_override_writes_the_file_and_leaves_the_session() {
        let fixture = SettingsFixture::new("save-override");
        let app = fixture.app(ConfigSource::Environment, None, None);
        let config = fixture.config(BrowserChoice::DefaultBrowser);

        let outcome = save_config(&app.state(), config.clone()).unwrap();

        assert!(outcome.env_override_active);
        assert!(!outcome.started && !outcome.restart_required);
        assert_eq!(fixture.store.load(), Ok(Some(config.clone())));
        let state = app.state::<ShellState>();
        assert_eq!(*lock(&state.links.browser), BrowserChoice::DefaultBrowser);
        assert_eq!(*lock(&state.source), ConfigSource::Environment);
        assert!(!state.supervisor.is_configured());
        assert_eq!(get_settings(app.state()).config, Some(config));
    }

    #[cfg(unix)]
    #[test]
    fn without_an_override_settings_come_from_the_running_configuration() {
        let fixture = SettingsFixture::new("file-mode");
        let running = fixture.config(BrowserChoice::Chrome);
        // A file changed behind the app's back is not what is shown.
        fixture
            .store
            .save(&fixture.config(BrowserChoice::DefaultBrowser))
            .unwrap();
        let app = fixture.app(ConfigSource::File, Some(running.clone()), None);

        let view = get_settings(app.state());
        assert_eq!(view.config, Some(running.clone()));
        assert_eq!(view.saved_problem, None);

        let outcome = save_config(&app.state(), running.clone()).unwrap();
        assert!(!outcome.env_override_active);
        assert_eq!(fixture.store.load(), Ok(Some(running)));
        assert!(app.state::<ShellState>().supervisor.is_configured());
    }

    #[test]
    fn the_settings_page_provides_what_show_script_calls() {
        // The eval is guarded, so a renamed function or element would fail
        // silently; pin the contract with the bundled page.
        let script = include_str!("../../ui/settings.js");
        let page = include_str!("../../ui/settings.html");
        assert!(script.contains("window.lrhShowSection = "));
        assert!(script.contains("window.lrhInitialSection === \"details\""));
        assert!(script.contains("$(\"server-details\")"));
        assert!(page.contains("id=\"server-details\""));
    }

    #[cfg(unix)]
    #[test]
    fn a_symlinked_workspace_is_the_same_directory() {
        let root = std::env::temp_dir().join(format!(
            "lrh-console-same-dir-{}-{:?}",
            std::process::id(),
            std::thread::current().id()
        ));
        // A run that panicked may have left this behind.
        let _ = std::fs::remove_dir_all(&root);
        let real = root.join("real");
        let link = root.join("link");
        let other = root.join("other");
        std::fs::create_dir_all(&real).unwrap();
        std::fs::create_dir_all(&other).unwrap();
        std::os::unix::fs::symlink(&real, &link).unwrap();

        assert_eq!(same_directory(&link, &real), Some(true));
        assert_eq!(same_directory(&real, &real), Some(true));
        assert_eq!(same_directory(&link, &other), Some(false));
        assert_eq!(same_directory(&root.join("missing"), &real), None);
        std::fs::remove_dir_all(&root).unwrap();
    }

    #[test]
    fn menu_enablement_follows_state() {
        let running = MenuEnablement::for_state(State::Running, true);
        assert!(!running.start && running.stop && running.restart && running.running_views);
        assert_eq!(
            MenuEnablement::for_state(State::Starting, true),
            MenuEnablement::BUSY
        );
        let stopped = MenuEnablement::for_state(State::Stopped, true);
        assert!(stopped.start && !stopped.stop && !stopped.restart && !stopped.running_views);
        assert!(!MenuEnablement::for_state(State::Failed, false).start);
    }

    #[test]
    fn zoom_has_chrome_shortcuts_and_the_label_shows_the_level() {
        assert_eq!(ZOOM_IN_SHORTCUT, "CmdOrCtrl+=");
        assert_eq!(ZOOM_OUT_SHORTCUT, "CmdOrCtrl+-");
        assert_eq!(ACTUAL_SIZE_SHORTCUT, "CmdOrCtrl+0");
        // Statusboard gave up ⌘0 to Actual Size.
        assert_eq!(STATUSBOARD_SHORTCUT, "CmdOrCtrl+Shift+H");
        assert_ne!(STATUSBOARD_SHORTCUT, ACTUAL_SIZE_SHORTCUT);
        assert_eq!(actual_size_label(1.0), "Actual Size");
        assert_eq!(actual_size_label(1.25), "Actual Size (125%)");
        assert_eq!(actual_size_label(0.67), "Actual Size (67%)");
    }

    #[test]
    fn a_confirmed_restart_holds_the_guard_until_the_worker_claims_it() {
        let guard = RestartGuard::default();
        assert!(guard.begin());
        assert!(!guard.begin(), "a second press must not open another");

        // Restart chosen while running: request it, and keep the guard.
        assert!(guard.answered(true, true));
        assert!(!guard.begin(), "still held until the worker claims it");
        guard.claimed();
        assert!(guard.begin());

        // Cancel, or a server that stopped meanwhile: release at once.
        assert!(!guard.answered(false, true));
        assert!(guard.begin());
        assert!(!guard.answered(true, false));
        assert!(guard.begin());

        // A restart from Settings while the prompt is open leaves it the
        // only prompt.
        guard.claimed();
        assert!(!guard.begin());
    }

    #[test]
    fn one_item_starts_a_stopped_server_and_restarts_a_running_one() {
        let at =
            |state, configured| server_item_action(MenuEnablement::for_state(state, configured));
        assert_eq!(at(State::Stopped, true), Some(Action::Start));
        assert_eq!(at(State::Failed, true), Some(Action::Start));
        assert_eq!(at(State::Running, true), Some(Action::Restart));
        // Busy, or nothing to start: the item is disabled.
        assert_eq!(at(State::Starting, true), None);
        assert_eq!(at(State::Stopping, true), None);
        assert_eq!(at(State::Stopped, false), None);
        assert_eq!(server_item_label(Action::Start), "Start Server");
        assert_eq!(server_item_label(Action::Restart), "Restart Server");
        assert_eq!(SERVER_SHORTCUT, "CmdOrCtrl+Shift+I");
        assert_eq!(
            RESTART_PROMPT,
            "Restart the server? The current page will reload."
        );
    }

    fn status(state: State, error: Option<SupervisorError>) -> Status {
        Status {
            state,
            handshake: None,
            last_error: error,
            last_exit_code: None,
        }
    }

    fn error(kind: ErrorKind, backend_code: Option<&str>) -> SupervisorError {
        let mut error = crate::supervisor::SupervisorError {
            kind,
            message: "x".into(),
            backend_error: None,
            exit_code: None,
            stderr_tail: String::new(),
        };
        if let Some(code) = backend_code {
            error.backend_error = Some(serde_json::json!({"code": code}));
        }
        error
    }

    #[test]
    fn an_unusable_profile_keeps_its_page_through_status_checks() {
        for (state, configured) in [(State::Stopped, false), (State::Failed, true)] {
            assert_eq!(
                main_page(&Profile::Invalid, &status(state, None), configured).query(),
                Some("state=bad_profile")
            );
        }
        assert_eq!(
            main_page(&Profile::Default, &status(State::Stopped, None), false).query(),
            Some("state=setup")
        );
    }

    #[test]
    fn titles_carry_the_profile_name_while_loading_too() {
        let work = Profile::Named("work".into());
        assert_eq!(main_title(&Profile::Default, false), "LRH Console");
        assert_eq!(
            main_title(&Profile::Default, true),
            "LRH Console \u{2014} Loading\u{2026}"
        );
        assert_eq!(
            main_title(&work, true),
            "LRH Console \u{2014} work \u{2014} Loading\u{2026}"
        );
    }

    #[test]
    fn pages_follow_state_and_failure_kind() {
        assert_eq!(
            page_for_status(&status(State::Stopped, None), false).query(),
            Some("state=setup")
        );
        assert_eq!(
            page_for_status(&status(State::Stopped, None), true).query(),
            Some("state=stopped")
        );
        assert_eq!(
            page_for_status(&status(State::Starting, None), true).query(),
            Some("state=starting")
        );
        let incompatible = status(
            State::Failed,
            Some(error(ErrorKind::IncompatibleBackend, None)),
        );
        assert_eq!(
            page_for_status(&incompatible, true).query(),
            Some("state=incompatible&code=incompatible_backend")
        );
        let bad_workspace = status(
            State::Failed,
            Some(error(
                ErrorKind::BackendFailed,
                Some("workspace_not_lrh_project"),
            )),
        );
        assert_eq!(
            page_for_status(&bad_workspace, true).query(),
            Some("state=failed&code=workspace_not_lrh_project")
        );
    }

    #[test]
    fn a_running_backend_opens_on_the_statusboard() {
        assert_eq!(
            home_page("http://127.0.0.1:50543/").map(String::from),
            Some("http://127.0.0.1:50543/meta".to_string())
        );
        assert_eq!(home_page("not a url"), None);
    }

    #[test]
    fn only_non_loopback_web_links_are_external() {
        let url = |text: &str| Url::parse(text).unwrap();
        assert!(is_external_link(&url("https://github.com/xenotaur")));
        assert!(!is_external_link(&url("http://127.0.0.1:50543/meta")));
        assert!(!is_external_link(&url("http://localhost:50543/")));
        assert!(!is_external_link(&url("http://[::1]:50543/")));
        for local in [
            "http://localhost.:50543/",
            "http://127.0.0.2:50543/",
            "http://0.0.0.0:50543/",
            "http://[::ffff:127.0.0.1]:50543/",
            "http://app.localhost/",
        ] {
            assert!(!is_external_link(&url(local)), "{local} is local");
        }
        assert!(!is_external_link(&url("file:///etc/passwd")));
        assert!(!is_external_link(&status_url("stopped", None)));
    }

    const CLAUDE_LINK: &str =
        "claude://claude.ai/epitaxy/local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa";
    const CODEX_LINK: &str = "codex://threads/01a032cd-cef2-73c0-9714-b61b36ae4513";

    fn parse(text: &str) -> Url {
        Url::parse(text).unwrap()
    }

    /// Waits for the background handoff thread to record a result.
    fn wait_for_last(links: &LinkHandoff) -> Option<Result<Handoff, String>> {
        for _ in 0..400 {
            if let Some(result) = links.last() {
                return Some(result);
            }
            thread::sleep(Duration::from_millis(5));
        }
        None
    }

    fn opened_ok(note: &str) -> Result<Handoff, String> {
        Ok(Handoff {
            opened: browser::Opened::VendorApp,
            note: Some(note.to_string()),
        })
    }

    #[test]
    fn session_links_are_not_external_links() {
        assert!(!is_external_link(&parse(CLAUDE_LINK)));
        assert!(!is_external_link(&parse(CODEX_LINK)));
        assert!(browser::validate_session_link(&parse(CLAUDE_LINK)).is_ok());
        assert!(browser::validate_session_link(&parse(CODEX_LINK)).is_ok());
    }

    static ALLOWED_CALLS: Mutex<Vec<String>> = Mutex::new(Vec::new());

    fn recording_opener(url: &Url) -> Result<Handoff, String> {
        ALLOWED_CALLS.lock().unwrap().push(url.as_str().to_string());
        opened_ok("recorded")
    }

    #[test]
    fn an_allowlisted_session_link_goes_to_the_session_opener() {
        let links = Arc::new(LinkHandoff::default());
        links.set_session_opener(recording_opener);

        links.offer(&parse(CLAUDE_LINK));

        assert_eq!(wait_for_last(&links), Some(opened_ok("recorded")));
        assert_eq!(
            *ALLOWED_CALLS.lock().unwrap(),
            vec![CLAUDE_LINK.to_string()]
        );
    }

    fn failing_opener(_url: &Url) -> Result<Handoff, String> {
        Err("the app opener failed (exit status: 1)".to_string())
    }

    #[test]
    fn a_failed_session_handoff_is_recorded_in_the_last_result() {
        let links = Arc::new(LinkHandoff::default());
        links.set_session_opener(failing_opener);

        links.offer(&parse(CODEX_LINK));

        assert_eq!(
            wait_for_last(&links),
            Some(Err("the app opener failed (exit status: 1)".to_string()))
        );
    }

    static REFUSED_CALLS: Mutex<Vec<String>> = Mutex::new(Vec::new());

    fn refused_opener(url: &Url) -> Result<Handoff, String> {
        REFUSED_CALLS.lock().unwrap().push(url.as_str().to_string());
        opened_ok("must not happen")
    }

    #[test]
    fn links_outside_the_allowlist_never_reach_the_session_opener() {
        let links = Arc::new(LinkHandoff::default());
        links.set_session_opener(refused_opener);

        // None of these is an external web link either, so nothing at all may
        // be launched for them (an external link would open the real browser,
        // so none is offered here).
        for refused in [
            "javascript:alert(1)",
            "file:///etc/passwd",
            "tauri://localhost/index.html",
            "vscode://file/etc/passwd",
            "http://127.0.0.1:50543/meta",
            "claude://evil.example/epitaxy/local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa",
            "claude://claude.ai/epitaxy/local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa/extra",
            "claude://claude.ai/epitaxy/local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa?x=1",
            "claude://user@claude.ai/epitaxy/local_a6e3e7d1-6dca-4a75-999f-73b646ceb1fa",
            "codex://threads/not-a-uuid",
            "codex://other/01a032cd-cef2-73c0-9714-b61b36ae4513",
        ] {
            links.offer(&parse(refused));
        }
        thread::sleep(Duration::from_millis(50));

        assert!(REFUSED_CALLS.lock().unwrap().is_empty());
        assert_eq!(links.last(), None);
    }

    static LIMITED_CALLS: Mutex<Vec<String>> = Mutex::new(Vec::new());

    fn limited_opener(url: &Url) -> Result<Handoff, String> {
        LIMITED_CALLS.lock().unwrap().push(url.as_str().to_string());
        opened_ok("limited")
    }

    #[test]
    fn session_links_share_the_one_per_second_limit() {
        let links = Arc::new(LinkHandoff::default());
        links.set_session_opener(limited_opener);
        let start = std::time::Instant::now();

        links.offer(&parse(CLAUDE_LINK));
        assert!(wait_for_last(&links).is_some());
        links.offer(&parse(CODEX_LINK));
        thread::sleep(Duration::from_millis(50));

        if start.elapsed() < crate::browser::MIN_HANDOFF_INTERVAL {
            assert_eq!(
                *LIMITED_CALLS.lock().unwrap(),
                vec![CLAUDE_LINK.to_string()]
            );
        }
    }
}
