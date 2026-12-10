# RCA — build_image failure (run e85adbc8-0b1b-4b5e-80ce-0ac451d228cd)

## Symptom
Initial deploy failed at **build_image**. Build log tail:

```
#37 33.31 [4/4] Building fresh packages...
/tmp/eas-update.sh: 3: cd: can't cd to /workspace/mobile
...
. Reason: exit status 2
[Container] Phase complete: BUILD State: FAILED
COMMAND_EXECUTION_ERROR
```

## Root cause
This deployment (`emergent-homecoming`, template `mono_fullstack_base_image`) is flagged as a **cross-platform (web + mobile) app**. The CodeBuild build driver therefore injects an **EAS (Expo) mobile update** step and runs it synchronously under `set -e`:

```
if [ -n "$EAS_SCRIPT_B64" ]; then
  docker run --rm -v "$CODEBUILD_SRC_DIR:/workspace" ... "$MOBILE_IMAGE" sh /tmp/eas-update.sh
fi
```

`eas-update.sh` begins with `cd /workspace/mobile`. **There is no `mobile/` directory in the deployed source**, so the `cd` returns exit 2, which under `set -e` aborts the whole BUILD phase before the image is pushed (POST_BUILD then reports `ECR .../customers-app-3:<run> not found`).

### Evidence gathered (eph sandbox on this run's source)
- No `/app/mobile`, no `app.json`, no `eas.json` anywhere in the pulled source (searched to depth 5).
- `/app/cross_platform_blueprint.md` explicitly states the plan: *"Target Platform (Adding): Mobile. The `/app/mobile` directory is currently a blank Expo scaffolding with basic expo-router setup and react-native."* — i.e. a `mobile/` dir is **expected** but absent.
- `/app/.emergent/cross_platform_fork_in_progress` marker is **present** → the cross-platform fork setup was not completed. (`.fork_pod_run_id` = e6a50579-e9f5-404d-85dd-8e8b67cec696.)
- `.gitignore` does **not** ignore `mobile/` (its "Mobile development" block only ignores `android-sdk/`, `credentials.json`, `*.key`, `.credentials`), so the directory was not stripped by an ignore rule — it simply does not exist in preview `/app`.
- The EAS invocation + `EAS_SCRIPT_B64` / `MOBILE_IMAGE` are set by the platform build driver (CodeBuild buildspec), **not** by any of the 6 editable manifest files (Dockerfile, Dockerfile.cloudbuild, build-frontend-artifacts.sh, config.yaml, entrypoint.sh, nginx.conf). The Dockerfile only references `MOBILE_IMAGE` as an unused ARG with a comment: *"Mobile (Expo) is built externally via EAS."*

## Why not fixed here
- Not manifest-caused: the failing command is in the platform-generated buildspec, which the deployer cannot edit.
- The real gap is missing source (`/app/mobile` Expo project) + an incomplete cross-platform fork. Creating that scaffold is source work owned by E1, not the deployer. A `resume_pipeline` with no change would hit the identical `cd /workspace/mobile` failure.

## Suggested fix (handoff to E1)
Complete the cross-platform setup **before** redeploying:
1. Generate/commit the `/app/mobile` Expo scaffold (expo-router + react-native, with its `app.json`/`eas.json`) described in `cross_platform_blueprint.md`, so it is present in the preview `/app` and gets pulled into the build.
2. Ensure `.emergent/cross_platform_fork_in_progress` is cleared once setup is complete (its presence indicates the fork was left mid-flight).
3. Redeploy.

Alternative: if a mobile target is **not** intended for this deployment, the cross-platform/EAS flag on the deployment must be cleared so the build stops injecting the EAS step (platform/orchestration side) — otherwise every build will keep failing on the missing `mobile/` dir.
