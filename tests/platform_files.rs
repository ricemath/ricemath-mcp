//! Given this pure Python repository, the shared platform workflows do not apply,
//! no retired macOS runner is named, and .gitattributes sets LF line ends.

use std::fs;
use std::path::Path;

fn workflow_text() -> (Vec<String>, String) {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join(".github/workflows");
    let (mut names, mut text) = (Vec::new(), String::new());
    if let Ok(entries) = fs::read_dir(dir) {
        for e in entries.flatten() {
            names.push(e.file_name().to_string_lossy().into_owned());
            text.push_str(&fs::read_to_string(e.path()).unwrap_or_default());
        }
    }
    (names, text)
}

#[test]
fn shared_platform_workflows_do_not_apply_and_no_retired_macos_runner() {
    let (names, text) = workflow_text();
    assert!(!names.iter().any(|n| n == "release-ci.yml" || n == "wheels.yml"));
    assert!(!text.contains("platform-tests.yml") && !text.contains("platform-wheels.yml"));
    assert!(!text.contains("macos-13") && !text.contains("macos-14"));
}

#[test]
fn gitattributes_sets_lf_for_all_text() {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join(".gitattributes");
    let text = fs::read_to_string(path).expect(".gitattributes exists");
    assert!(text.lines().any(|l| l.trim() == "* text=auto eol=lf"));
}
