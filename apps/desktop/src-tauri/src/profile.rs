//! Named profiles: which one was asked for, and what it changes
//! (WI-LRH-CONSOLE-PROFILES).
//!
//! A named profile has its own app files, its own Meta data, and on macOS 14
//! and later its own web data. The Console picks its settings file before it
//! starts the Python backend, so it cannot ask `lrh.meta.profiles` where a
//! profile lives. The layout is a shared contract instead, checked against
//! `tests/fixtures/meta/profile_layout.json`.

use std::ffi::OsString;
use std::path::{Path, PathBuf};

use crate::supervisor::LaunchConfig;

/// Selects the profile when `--profile` is not given.
pub const ENV_PROFILE: &str = "LRH_CONSOLE_PROFILE";
/// The command-line flag; it wins over [`ENV_PROFILE`].
pub const PROFILE_FLAG: &str = "--profile";
/// The variables a named profile's backend is started with.
const BACKEND_PROFILE: &str = "LRH_PROFILE";
const BACKEND_CONFIG: &str = "LRH_CONFIG";
/// The name that means "no profile".
const DEFAULT_NAME: &str = "default";
const MAX_NAME_LENGTH: usize = 32;

/// The profile this run of the app was started under.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub enum Profile {
    /// No profile: every location is where it was before profiles.
    #[default]
    Default,
    /// A valid profile name.
    Named(String),
    /// A name that cannot be used. The app starts no backend and touches no
    /// settings or web data, rather than falling back to the default.
    Invalid,
}

/// True for a name matching `[a-z0-9][a-z0-9_-]{0,31}`.
pub fn is_valid_name(name: &str) -> bool {
    let plain = |byte: u8| byte.is_ascii_lowercase() || byte.is_ascii_digit();
    name.len() <= MAX_NAME_LENGTH
        && name.bytes().next().is_some_and(plain)
        && name
            .bytes()
            .all(|byte| plain(byte) || byte == b'_' || byte == b'-')
}

impl Profile {
    /// Reads the profile from `args` (`--profile X` or `--profile=X`, the
    /// last one given) and otherwise from [`ENV_PROFILE`]. Empty or
    /// `default` means no profile.
    pub fn select(
        args: impl IntoIterator<Item = OsString>,
        env: impl Fn(&str) -> Option<OsString>,
    ) -> Self {
        let mut flag: Option<OsString> = None;
        let mut args = args.into_iter();
        while let Some(arg) = args.next() {
            let Some(text) = arg.to_str() else {
                // `--profile=<bytes that are not text>` is still a bad name.
                if arg.as_encoded_bytes().starts_with(b"--profile=") {
                    return Profile::Invalid;
                }
                continue;
            };
            if text == PROFILE_FLAG {
                // A flag with no value is a mistake, not a request for the
                // default profile.
                match args.next() {
                    Some(value) => flag = Some(value),
                    None => return Profile::Invalid,
                }
            } else if let Some(value) = text
                .strip_prefix(PROFILE_FLAG)
                .and_then(|rest| rest.strip_prefix('='))
            {
                flag = Some(value.into());
            }
        }
        match flag.or_else(|| env(ENV_PROFILE)) {
            None => Profile::Default,
            Some(value) => match value.to_str() {
                Some("" | DEFAULT_NAME) => Profile::Default,
                Some(name) if is_valid_name(name) => Profile::Named(name.to_string()),
                _ => Profile::Invalid,
            },
        }
    }

    /// The name of a named profile.
    pub fn name(&self) -> Option<&str> {
        match self {
            Profile::Named(name) => Some(name),
            _ => None,
        }
    }

    /// Where this profile keeps the app's own files, given the app config
    /// directory. `None` for an invalid profile, which has none.
    pub fn app_dir(&self, base: &Path) -> Option<PathBuf> {
        match self {
            Profile::Default => Some(base.to_path_buf()),
            Profile::Named(name) => Some(base.join("profiles").join(name)),
            Profile::Invalid => None,
        }
    }

    /// Makes `launch` start the backend under this profile.
    ///
    /// The default profile removes an inherited `LRH_PROFILE`, so a variable
    /// left in the environment cannot move it to another profile's data.
    pub fn apply(&self, launch: &mut LaunchConfig, env: impl Fn(&str) -> Option<OsString>) {
        match self {
            Profile::Named(name) => {
                launch.env.push((BACKEND_PROFILE.into(), name.into()));
                if let Some(path) = meta_config_path(name, env) {
                    launch.env.push((BACKEND_CONFIG.into(), path.into()));
                }
            }
            Profile::Default | Profile::Invalid => {
                launch.env_remove.push(BACKEND_PROFILE.into());
            }
        }
    }

    /// The web data store for this profile's windows: a fixed identifier per
    /// name. macOS 14 and later keep each store separately; older versions
    /// ignore it and share one.
    pub fn data_store_identifier(&self) -> Option<[u8; 16]> {
        // 128-bit FNV-1a. It only has to be stable and different per name.
        const OFFSET: u128 = 0x6c62272e07bb014262b821756295c58d;
        const PRIME: u128 = 0x0000000001000000000000000000013b;
        let name = self.name()?;
        let hash = b"lrh-console-profile:"
            .iter()
            .chain(name.as_bytes())
            .fold(OFFSET, |hash, byte| {
                (hash ^ u128::from(*byte)).wrapping_mul(PRIME)
            });
        Some(hash.to_be_bytes())
    }

    /// `title`, marked with the profile's name.
    pub fn titled(&self, title: &str) -> String {
        match self.name() {
            Some(name) => format!("{title} \u{2014} {name}"),
            None => title.to_string(),
        }
    }
}

/// The Meta config file of a named profile:
/// `<config home>/lrh/profiles/<name>/config.toml`, where the config home is
/// an absolute `XDG_CONFIG_HOME`, else `.config` under `HOME`.
pub fn meta_config_path(name: &str, env: impl Fn(&str) -> Option<OsString>) -> Option<PathBuf> {
    let absolute = |variable: &str| {
        env(variable)
            .map(PathBuf::from)
            .filter(|path| path.is_absolute())
    };
    let config_home = match absolute("XDG_CONFIG_HOME") {
        Some(path) => path,
        None => absolute("HOME")
            .or_else(std::env::home_dir)?
            .join(".config"),
    };
    Some(
        config_home
            .join("lrh")
            .join("profiles")
            .join(name)
            .join("config.toml"),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn env_of<'a>(pairs: &'a [(&str, &str)]) -> impl Fn(&str) -> Option<OsString> + 'a {
        move |name| {
            pairs
                .iter()
                .find(|(key, _)| *key == name)
                .map(|(_, value)| OsString::from(value))
        }
    }

    fn select(args: &[&str], env: &[(&str, &str)]) -> Profile {
        Profile::select(args.iter().map(OsString::from), env_of(env))
    }

    fn fixture() -> serde_json::Value {
        let path = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../../tests/fixtures/meta/profile_layout.json");
        serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap()
    }

    #[test]
    fn names_follow_the_shared_fixture() {
        let fixture = fixture();
        let names = |key: &str| {
            fixture[key]
                .as_array()
                .unwrap()
                .iter()
                .map(|name| name.as_str().unwrap().to_string())
                .collect::<Vec<_>>()
        };
        for name in names("valid_names") {
            assert!(is_valid_name(&name), "{name:?} should be valid");
        }
        for name in names("invalid_names") {
            assert!(!is_valid_name(&name), "{name:?} should be invalid");
            assert_eq!(select(&["app", "--profile", &name], &[]), Profile::Invalid);
        }
        assert!(!is_valid_name(""));
    }

    #[test]
    fn meta_config_paths_follow_the_shared_fixture() {
        let fixture = fixture();
        let mut named = 0;
        for case in fixture["profiles"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            if name == DEFAULT_NAME {
                continue;
            }
            named += 1;
            let path = meta_config_path(name, |variable| {
                case["environ"][variable].as_str().map(OsString::from)
            });
            assert_eq!(
                path,
                Some(PathBuf::from(case["config_path"].as_str().unwrap())),
                "{}",
                case["case"]
            );
        }
        assert!(named > 0);
    }

    #[test]
    fn the_flag_wins_over_the_environment() {
        let env = [(ENV_PROFILE, "from-env")];
        assert_eq!(select(&["app"], &env), Profile::Named("from-env".into()));
        for args in [
            &["app", "--profile", "work"][..],
            &["app", "--profile=work"][..],
            &["app", "--profile", "other", "--profile=work"][..],
        ] {
            assert_eq!(select(args, &env), Profile::Named("work".into()));
        }
        assert_eq!(
            select(&["app", "--profile", "default"], &env),
            Profile::Default
        );
        assert_eq!(select(&["app", "--profile="], &env), Profile::Default);
    }

    #[test]
    fn no_selection_is_the_default_and_a_bad_one_never_is() {
        assert_eq!(select(&["app"], &[]), Profile::Default);
        assert_eq!(select(&["app"], &[(ENV_PROFILE, "")]), Profile::Default);
        assert_eq!(
            select(&["app"], &[(ENV_PROFILE, "default")]),
            Profile::Default
        );
        assert_eq!(
            select(&["app"], &[(ENV_PROFILE, "../up")]),
            Profile::Invalid
        );
        assert_eq!(select(&["app", "--profile"], &[]), Profile::Invalid);
    }

    #[cfg(unix)]
    #[test]
    fn a_name_that_is_not_text_is_invalid() {
        use std::os::unix::ffi::OsStringExt;
        for arg in [&b"--profile=\xff"[..], &b"\xff"[..]] {
            let bytes = OsString::from_vec(arg.to_vec());
            let args: Vec<OsString> = if arg.starts_with(b"--") {
                vec!["app".into(), bytes]
            } else {
                vec!["app".into(), PROFILE_FLAG.into(), bytes]
            };
            assert_eq!(Profile::select(args, env_of(&[])), Profile::Invalid);
        }
    }

    #[test]
    fn app_files_of_a_named_profile_sit_under_profiles() {
        let base = Path::new("/base");
        assert_eq!(Profile::Default.app_dir(base), Some("/base".into()));
        assert_eq!(
            Profile::Named("work".into()).app_dir(base),
            Some("/base/profiles/work".into())
        );
        assert_eq!(Profile::Invalid.app_dir(base), None);
    }

    #[test]
    fn a_named_profile_sets_the_backend_variables() {
        let mut launch = LaunchConfig::new("/x/lrh", "/w");
        Profile::Named("work".into()).apply(&mut launch, env_of(&[("HOME", "/home/u")]));
        assert_eq!(
            launch.env,
            vec![
                ("LRH_PROFILE".into(), "work".into()),
                (
                    "LRH_CONFIG".into(),
                    "/home/u/.config/lrh/profiles/work/config.toml".into()
                ),
            ]
        );
        assert!(launch.env_remove.is_empty());
    }

    #[test]
    fn the_default_profile_removes_an_inherited_profile() {
        let mut launch = LaunchConfig::new("/x/lrh", "/w");
        Profile::Default.apply(&mut launch, env_of(&[]));
        assert!(launch.env.is_empty());
        assert_eq!(launch.env_remove, vec![OsString::from("LRH_PROFILE")]);
    }

    #[test]
    fn data_stores_are_fixed_per_name_and_only_for_named_profiles() {
        let work = Profile::Named("work".into()).data_store_identifier();
        assert_eq!(work, Profile::Named("work".into()).data_store_identifier());
        assert_ne!(work, Profile::Named("play".into()).data_store_identifier());
        assert_eq!(Profile::Default.data_store_identifier(), None);
        assert_eq!(Profile::Invalid.data_store_identifier(), None);
    }

    #[test]
    fn titles_show_the_profile_name() {
        assert_eq!(Profile::Default.titled("LRH Console"), "LRH Console");
        assert_eq!(
            Profile::Named("work".into()).titled("LRH Console"),
            "LRH Console \u{2014} work"
        );
    }
}
