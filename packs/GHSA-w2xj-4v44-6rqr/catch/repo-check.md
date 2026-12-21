# Repo-content checks (run on PR content BEFORE plumber analyses it)

Both plumber issues are driven by files in the analysed branch, so the cheapest control is to inspect
those files first. These checks need no runner telemetry.

## Issue 1: fork sets gitleaksPath
```sh
# Fail if the PR's .plumber.yaml sets gitleaksPath at all (a trusted config should come from --config)
git diff --name-only origin/main...HEAD | grep -qx '.plumber.yaml' && grep -n 'gitleaksPath' .plumber.yaml && exit 1
```

## Issue 2: include:local walks out of the repo
```sh
# Fail on include:local paths with ../ segments, or any committed symlink pointing outside the checkout
grep -nE "local:\s*['\"]?(\.\./|/)" .gitlab-ci.yml && exit 1
find . -type l -exec sh -c 'case "$(readlink -f "$1")" in "$PWD"/*) ;; *) echo "symlink leaves repo: $1"; exit 1;; esac' _ {} \;
```

## Limits
- These are preventive checks on content, not detections of an attack in progress.
- A fork can change the workflow that runs these checks too: run them from a protected workflow
  (e.g. `pull_request` with read-only token, or a required check defined on the base branch).
