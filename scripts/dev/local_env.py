#!/usr/bin/env python3
"""Start, stop, inspect, and verify the local WT Media environment.

Implementation behind bin/control.sh. Verbs: up, all, stop, status, verify,
build-dmg, launch-dmg.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = Path(__file__).resolve().parents[2]
if str(WORKSPACE_DIR) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_DIR))

from scripts.lib.worktrees import (
    RUNTIME_REPOS, WTError, environment_owner, lock, main_workspace, read_receipt,
    repositories, require_repo, state_root, write_receipt,
)

MAIN_WORKSPACE = main_workspace(WORKSPACE_DIR)
ROOT_DIR = MAIN_WORKSPACE.parent
REPOSITORIES = repositories(WORKSPACE_DIR)
MANAGED_ENVIRONMENT = WORKSPACE_DIR != MAIN_WORKSPACE
CLOUD_DIR = REPOSITORIES.get("wt-media-cloud", WORKSPACE_DIR.parent / "wt-media-cloud")
AGENT_OVERRIDE = os.environ.get("WT_MEDIA_AGENT_SOURCE_DIR")
AGENT_DIR = Path(AGENT_OVERRIDE) if AGENT_OVERRIDE else REPOSITORIES.get(
    "wt-media-agent", WORKSPACE_DIR.parent / "wt-media-agent"
)
DESKTOP_DIR = REPOSITORIES.get("wt-media-desktop", WORKSPACE_DIR.parent / "wt-media-desktop")
RUNTIME_DIR = Path(os.environ.get("WT_MEDIA_M2B_RUNTIME_DIR", ROOT_DIR / ".local" / "m2b"))
LOG_DIR = RUNTIME_DIR / "logs"
PID_DIR = RUNTIME_DIR / "pids"

CLOUD_HOST = os.environ.get("WT_MEDIA_CLOUD_HOST", "127.0.0.1")
CLOUD_PORT = os.environ.get("WT_MEDIA_CLOUD_PORT", "8188")
CLOUD_ADDR = f"{CLOUD_HOST}:{CLOUD_PORT}"
CLOUD_BASE_URL = f"http://{CLOUD_ADDR}"
MYSQL_DSN = os.environ.get(
    "WT_MEDIA_MYSQL_DSN",
    "root:root123@tcp(127.0.0.1:3306)/wt_media_cloud?parseTime=true&multiStatements=true",
)

AGENT_HOST = os.environ.get("WT_MEDIA_AGENT_HOST", "127.0.0.1")
AGENT_PORT = os.environ.get("WT_MEDIA_AGENT_PORT", "8765")
AGENT_ADDR = f"{AGENT_HOST}:{AGENT_PORT}"
AGENT_BASE_URL = f"http://{AGENT_ADDR}"

# 两个前端 dev server，复述 wt-media-cloud/web 两个 vite 配置的 server.port。
WEB_DEV_HOST = os.environ.get("WT_MEDIA_WEB_DEV_HOST", "127.0.0.1")
WEB_DEV_PORT = os.environ.get("WT_MEDIA_WEB_DEV_PORT", "5173")
WEB_DEV_URL = f"http://{WEB_DEV_HOST}:{WEB_DEV_PORT}"
DESKTOP_DEV_PORT = os.environ.get("WT_MEDIA_DESKTOP_DEV_PORT", "5174")
DESKTOP_DEV_URL = f"http://{WEB_DEV_HOST}:{DESKTOP_DEV_PORT}"

# 两者共用同一个 index.html，靠 `desktop-html` 插件换入口——只有入口能分辨它们在哪个端口。
WEB_DEV_ENTRY = "/src/apps/cloud/main.ts"
DESKTOP_DEV_ENTRY = "/src/apps/desktop/main.ts"
BIT_API_URL = os.environ.get("WT_MEDIA_BITBROWSER_API_URL", "http://127.0.0.1:54345")
DOUYIN_ENV_FILE = Path(
    os.environ.get("WT_MEDIA_DOUYIN_ENV_FILE", CLOUD_DIR / ".env.local")
)

GO_BIN = Path(os.environ.get("GO_BIN", "/Users/aqiuye/Develop/workspace/devenv/go26/go/bin/go"))
GOROOT = os.environ.get("GOROOT", "/Users/aqiuye/Develop/workspace/devenv/go26/go")
GOPATH = os.environ.get("GOPATH", "/Users/aqiuye/Develop/workspace/devenv/go19/gopath")
AGENT_PYTHON = Path(os.environ.get("PYTHON_BIN", AGENT_DIR / ".venv" / "bin" / "python"))
# Where launch_dmg attaches the freshly built DMG. A fixed private mountpoint
# (instead of the default /Volumes/<product>) so the script never depends on the
# product or volume name, and never opens a leftover mount instead of the new build.
# Keep the legacy dmg-mount untouched: old DiskImages registrations can leave
# a ghost read-only mount there even after diskutil reports it unmounted.
DMG_MOUNT = RUNTIME_DIR / "desktop-review-mount"

# The Cloud worker's build output. A built binary rather than `go run` because
# `go run` compiles into a child of the `go` process, and the stop path can only
# signal the pid it recorded: CHG-20260930-069 measured that child surviving its
# parent as an orphan (pid 42569) still holding the same job loops. The build
# output lives under the tree's `.cache`, next to the server binary.
WORKER_BIN = CLOUD_DIR / ".cache" / "wt-media-discovery-worker"
COMPOSE_WORKER_BIN = CLOUD_DIR / ".cache" / "wt-media-compose-worker"
COMPOSE_SCHEDULER_BIN = CLOUD_DIR / ".cache" / "wt-media-compose-scheduler"

# Where `cargo tauri build` writes the app bundle and where this script assembles
# the DMG from it. The app bundle's own name is the product name from
# `tauri.conf.json`, so both are globbed/derived rather than written out here --
# the same reason `current_dmg()` globs.
APP_BUNDLE_DIR = DESKTOP_DIR / "target" / "release" / "bundle" / "macos"
DMG_DIR = DESKTOP_DIR / "target" / "release" / "bundle" / "dmg"

# The packaged app's main binary, which is also the process that supervises the
# sidecar it spawns. Matched by name rather than path: the app can run from the
# mount point or from a build tree, and both own the Agent port the same way.
DESKTOP_SHELL = "wt-media-desktop-shell"


def log(message: str) -> None:
    print(f"\n== {message} ==")


def ensure_dirs() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    PID_DIR.mkdir(parents=True, exist_ok=True)
    (CLOUD_DIR / ".cache" / "go-build").mkdir(parents=True, exist_ok=True)


def env_with(base: dict[str, str] | None = None, **kwargs: str) -> dict[str, str]:
    env = os.environ.copy()
    if base:
        env.update(base)
    env.update({k: v for k, v in kwargs.items() if v is not None})
    return env


def local_douyin_env() -> dict[str, str]:
    """Load repo-local Douyin credentials without putting them in source or Git.

    Explicit process environment variables always win. The file is intentionally
    limited to the Cloud crawler settings and must be owner-readable only.
    """
    if not DOUYIN_ENV_FILE.is_file():
        return {}
    permissions = DOUYIN_ENV_FILE.stat().st_mode & 0o777
    if permissions & 0o077:
        raise RuntimeError(
            f"Douyin env file must be owner-readable only (chmod 600): {DOUYIN_ENV_FILE}"
        )
    allowed = {
        "WT_MEDIA_DOUYIN_API_BASE",
        "WT_MEDIA_DOUYIN_API_KEY",
        "WT_MEDIA_DOUYIN_COOKIE",
        "WT_MEDIA_DOUYIN_AUTHOR_ENDPOINT",
    }
    values: dict[str, str] = {}
    for raw_line in DOUYIN_ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key not in allowed:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def cloud_runtime_env(**kwargs: str) -> dict[str, str]:
    """Build Cloud env with explicit shell variables taking precedence."""
    env = env_with(**kwargs)
    for key, value in local_douyin_env().items():
        env.setdefault(key, value)
    return env


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("+ " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env, check=True)


def http_json(url: str, timeout: float = 3.0) -> dict[str, object]:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
    return json.loads(raw)


def http_answers(url: str, timeout: float = 2.0) -> bool:
    """Whether anything HTTP answers at `url`, whatever the status code.

    A 401 is an answer. The packaged Agent only talks to callers holding the
    per-launch token Desktop generates and hands to it, so an unauthenticated
    probe from here is *expected* to be refused -- `src-tauri/src/commands/agent.rs`
    makes the same distinction, treating any HTTP answer as "something is
    listening" while `sidecar::readiness` asks the different question of whether
    the Agent can be used. Asking the second question here would report a healthy
    environment as down.
    """
    try:
        urllib.request.urlopen(url, timeout=timeout)
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:  # noqa: BLE001 - no answer is the reading this reports.
        return False


def wait_http(url: str, name: str, timeout_seconds: float = 20.0) -> None:
    deadline = time.time() + timeout_seconds
    last_error = ""
    while time.time() < deadline:
        try:
            http_json(url)
            print(f"{name}: PASS {url}")
            return
        except Exception as exc:  # noqa: BLE001 - report last readiness failure.
            last_error = str(exc)
            time.sleep(0.25)
    raise RuntimeError(f"{name}: FAIL {url}: {last_error}")


def dev_server_answers(url: str, entry: str, timeout: float = 2.0) -> bool:
    """`url` 是否由入口为 `entry` 的 Vite dev server 服务。

    `@vite/client` 只在 dev HTML 里（实测 dev 1 命中 / 打包产物 0），据此挡住 Cloud
    的 SPA 回退送来的打包 index.html。不能用 `wait_http`：它解析 JSON，这里回 HTML。
    """
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if response.status != 200:
                return False
            body = response.read().decode("utf-8", errors="ignore")
    except Exception:  # noqa: BLE001 - no answer is the reading this reports.
        return False
    return "@vite/client" in body and entry in body


def wait_dev_server(url: str, name: str, entry: str, timeout_seconds: float = 60.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if dev_server_answers(url, entry):
            print(f"{name}: PASS {url}")
            return
        time.sleep(0.5)
    raise RuntimeError(f"{name}: FAIL {url}: no dev server serving {entry}")


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def pid_alive(pid_file: Path) -> bool:
    if not pid_file.exists():
        return False
    try:
        return process_alive(int(pid_file.read_text(encoding="utf-8").strip()))
    except ValueError:
        return False


def close_desktop_app() -> None:
    """Close the packaged app and wait for the Agent port it supervises to free.

    The app owns its Agent's lifecycle -- `src-tauri` starts, supervises and
    stops the sidecar itself -- so the order matters in both directions: killing
    the sidecar behind the app's back gets it restarted, and launching an app
    while the previous one's sidecar still holds the port leaves the new one with
    nothing to bind.
    """
    subprocess.run(["pkill", "-f", DESKTOP_SHELL], check=False)
    deadline = time.time() + 15.0
    while time.time() < deadline and lsof_listener_pids(AGENT_PORT):
        time.sleep(0.3)
    stop_listener(AGENT_PORT, "agent port")
    wait_port_free(AGENT_PORT)


def hand_over_agent_port() -> None:
    """Stop this script's Agent so the app's own Agent can hold `AGENT_PORT`.

    Both the managed Python Agent and the packaged sidecar run the formal local
    bootstrap and file-transfer loop. Only one may own the port: the packaged
    app must bind its own sidecar and hand over its per-launch credential.
    Leaving the managed Agent listening would make that sidecar fail to bind,
    even though a health probe against the older listener still succeeds.
    """
    log("Handing the Agent port to the Desktop app")
    pid_file = PID_DIR / "agent.pid"
    if pid_alive(pid_file):
        pid = int(pid_file.read_text(encoding="utf-8").strip())
        os.kill(pid, signal.SIGTERM)
        print(f"agent: stopped pid {pid} from pid file")
    pid_file.unlink(missing_ok=True)
    stop_listener(AGENT_PORT, "agent")
    wait_port_free(AGENT_PORT)


def start_background(name: str, cmd: list[str], cwd: Path, env: dict[str, str]) -> None:
    ensure_dirs()
    pid_file = PID_DIR / f"{name}.pid"
    log_file = LOG_DIR / f"{name}.log"
    if pid_alive(pid_file):
        print(f"{name}: existing pid {pid_file.read_text(encoding='utf-8').strip()}")
        return
    with log_file.open("ab") as log_handle:
        child = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=log_handle,
            start_new_session=True,
        )
    pid_file.write_text(f"{child.pid}\n", encoding="utf-8")
    print(f"{name}: started pid {child.pid}, log {log_file}")


def run_migrations() -> None:
    log("Running Cloud migrations")
    run(
        ["scripts/migrate.sh"],
        cwd=CLOUD_DIR,
        env=env_with(
            GOROOT=GOROOT,
            GOPATH=GOPATH,
            GOCACHE=str(CLOUD_DIR / ".cache" / "go-build"),
            WT_MEDIA_MYSQL_DSN=MYSQL_DSN,
        ),
    )


def start_cloud() -> None:
    try:
        wait_http(f"{CLOUD_BASE_URL}/api/v1/health", "Cloud already healthy", timeout_seconds=1.0)
        return
    except Exception:
        pass
    log(f"Starting Cloud on {CLOUD_ADDR}")
    start_background(
        "cloud",
        [str(GO_BIN), "run", "./cmd/server"],
        CLOUD_DIR,
        cloud_runtime_env(
            GOROOT=GOROOT,
            GOPATH=GOPATH,
            GOCACHE=str(CLOUD_DIR / ".cache" / "go-build"),
            WT_MEDIA_CLOUD_HTTP_ADDR=CLOUD_ADDR,
            WT_MEDIA_MYSQL_DSN=MYSQL_DSN,
            WT_MEDIA_SESSION_COOKIE_SECURE="false",
        ),
    )
    wait_http(f"{CLOUD_BASE_URL}/api/v1/health", "Cloud")


def start_worker() -> None:
    """Start the Cloud worker as a managed component.

    The worker is where Cloud's polled jobs live -- `discovery-worker`,
    `material-prepare-worker` and `transfer-reconcile` are all registered on this
    one entry point (internal/bootstrap/jobs.go). `cmd/server` runs none of them,
    so before this component existed an environment could report healthy and
    still have no executor for anything Cloud prepares.

    The scheduler process (`cmd/discovery-scheduler`) is deliberately left out:
    it only enqueues new discoveries on a timer, which is noise for a local
    review environment and unrelated to whether work already queued gets done.
    """
    log("Building and starting Cloud worker")
    run(
        [str(GO_BIN), "build", "-o", str(WORKER_BIN), "./cmd/discovery-worker"],
        cwd=CLOUD_DIR,
        env=env_with(
            GOROOT=GOROOT,
            GOPATH=GOPATH,
            GOCACHE=str(CLOUD_DIR / ".cache" / "go-build"),
        ),
    )
    start_background("worker", [str(WORKER_BIN)], CLOUD_DIR, env_with())


def start_compose_worker() -> None:
    """Build and run the claim loop that drains pending compose tasks."""
    log("Building and starting Compose worker")
    run(
        [str(GO_BIN), "build", "-o", str(COMPOSE_WORKER_BIN), "./cmd/compose-worker"],
        cwd=CLOUD_DIR,
        env=env_with(
            GOROOT=GOROOT,
            GOPATH=GOPATH,
            GOCACHE=str(CLOUD_DIR / ".cache" / "go-build"),
        ),
    )
    start_background(
        "compose-worker", [str(COMPOSE_WORKER_BIN)], CLOUD_DIR,
        cloud_runtime_env(WT_MEDIA_MYSQL_DSN=MYSQL_DSN),
    )


def start_compose_scheduler() -> None:
    """Run composition schedules alongside their managed compose worker.

    Discovery scheduling remains excluded; this process only creates the
    enabled composition strategies' due batches.
    """
    log("Building and starting Compose scheduler")
    run(
        [str(GO_BIN), "build", "-o", str(COMPOSE_SCHEDULER_BIN), "./cmd/compose-scheduler"],
        cwd=CLOUD_DIR,
        env=env_with(GOROOT=GOROOT, GOPATH=GOPATH, GOCACHE=str(CLOUD_DIR / ".cache" / "go-build")),
    )
    pid_file = PID_DIR / "compose-scheduler.pid"
    if pid_alive(pid_file) and pid_file.stat().st_mtime_ns < COMPOSE_SCHEDULER_BIN.stat().st_mtime_ns:
        # Direct `up` may reuse processes. A successful rebuild must not leave
        # the old scheduler running against a newer binary on disk.
        pid = int(pid_file.read_text(encoding="utf-8").strip())
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        deadline = time.time() + 10.0
        while time.time() < deadline and process_alive(pid):
            time.sleep(0.2)
        if process_alive(pid):
            raise RuntimeError(f"Compose scheduler: pid {pid} is still running; PID retained")
        pid_file.unlink(missing_ok=True)
    start_background(
        "compose-scheduler", [str(COMPOSE_SCHEDULER_BIN)], CLOUD_DIR,
        cloud_runtime_env(WT_MEDIA_MYSQL_DSN=MYSQL_DSN),
    )


def start_agent() -> None:
    """Start this script's Agent, taking the Agent port if the app is holding it.

    One Agent fits on the port and the two are alternatives rather than
    neighbours: this is the headless environment, so it takes the port back. Left
    running, the app's Agent would keep the port and the Agent started below would
    die on `Address already in use` while `start_background` recorded its pid as
    if it had started -- and the checks that read the Agent's own state would be
    reading a caller it refuses (`verify_bitbrowser`).
    """
    if pid_alive(PID_DIR / "agent.pid"):
        return
    close_desktop_app()
    log(f"Starting Agent on {AGENT_ADDR}")
    start_background(
        "agent",
        [
            str(AGENT_PYTHON),
            "-m",
            "wt_media_agent.local_main",
        ],
        AGENT_DIR,
        env_with(
            PYTHONPATH="src",
            WT_MEDIA_AGENT_LOG_LEVEL="INFO",
            WT_MEDIA_BITBROWSER_API_URL=BIT_API_URL,
            WT_MEDIA_AGENT_RUN_RUNNER="true",
            WT_MEDIA_LOCAL_API_HOST=AGENT_HOST,
            WT_MEDIA_LOCAL_API_PORT=AGENT_PORT,
            WT_MEDIA_CLOUD_BASE_URL=CLOUD_BASE_URL,
        ),
    )
    wait_http(f"{AGENT_BASE_URL}/healthz", "Agent")


def start_dev_server(name: str, script: str, url: str, entry: str, port: str) -> None:
    """起一个前端 dev server。先清端口：Vite 带 strictPort，被占时子进程立刻退出，
    而 `start_background` 照样写 pid——随后探到的是别人的应答。"""
    if pid_alive(PID_DIR / f"{name}.pid"):
        return
    stop_listener(port, name)
    wait_port_free(port)
    log(f"Starting {name} on {url}")
    start_background(name, ["npm", "run", script], CLOUD_DIR / "web", env_with())
    wait_dev_server(url, name, entry)


def start_web_dev() -> None:
    """网页端 dev server：浏览器入口，`/home` 在这里。"""
    start_dev_server(
        "web-dev", "dev", f"{WEB_DEV_URL}/", WEB_DEV_ENTRY, WEB_DEV_PORT
    )


def start_desktop_dev() -> None:
    """桌面端 dev server：`http.js` 认 `location.port === '5174'`，交给这个 Vite 代理。"""
    start_dev_server(
        "desktop-dev",
        "dev:desktop",
        f"{DESKTOP_DEV_URL}/",
        DESKTOP_DEV_ENTRY,
        DESKTOP_DEV_PORT,
    )


def verify_dev_servers() -> None:
    log("Verifying front-end dev servers")
    for name, url, entry in (
        ("Web dev server", f"{WEB_DEV_URL}/", WEB_DEV_ENTRY),
        ("Desktop dev server", f"{DESKTOP_DEV_URL}/", DESKTOP_DEV_ENTRY),
    ):
        if not dev_server_answers(url, entry):
            raise RuntimeError(
                f"{name}: FAIL {url}: no dev server serving {entry}"
            )
        print(f"{name}: PASS {url}")


def verify_bitbrowser() -> None:
    log("Verifying BitBrowser through Agent")
    if not pid_alive(PID_DIR / "agent.pid"):
        # This reads the Agent's own view of BitBrowser, so it needs an Agent it
        # can query -- and after `launch-dmg` the port belongs to the packaged
        # app's, which refuses a caller without its token. Naming that beats
        # turning a 401 into "BitBrowser is not normal".
        raise RuntimeError(
            f"BitBrowser via Agent: cannot check -- {AGENT_ADDR} is not this script's "
            "Agent (the Desktop app's is serving it); start the headless environment "
            "with `bin/control.sh start`, or read it from the app"
        )
    data = http_json(f"{AGENT_BASE_URL}/api/v1/status")
    status = (data.get("data") or {}).get("bitbrowser_status") if isinstance(data.get("data"), dict) else None
    if status != "normal":
        raise RuntimeError(f"BitBrowser via Agent: FAIL status={status!r}")
    print("BitBrowser via Agent: PASS")


def built_app_bundle() -> Path:
    """The one `.app` `cargo tauri build` wrote.

    Globbed rather than named, for the same reason `current_dmg()` globs: the
    bundle is named after `productName` in `tauri.conf.json` (起飞 today), so a
    rename must not break this script.
    """
    apps = sorted(APP_BUNDLE_DIR.glob("*.app"))
    if len(apps) != 1:
        raise RuntimeError(
            f"Desktop app bundle: expected one .app under {APP_BUNDLE_DIR}, "
            f"found {[p.name for p in apps]}"
        )
    return apps[0]


def shipped_desktop_config(app: Path) -> Path:
    """The Cloud settings the packaged app resolves its origin from.

    `bundle.resources` in `tauri.conf.json` puts this file into the app's
    `Resources/`; the shell compiles it in with `include_str!` and hands
    `cloud.base_url` to the front end through `get_public_config`. The origin is
    therefore resolved at run time and absent from the JavaScript assets by
    design -- which is why `verify_assets` reads it here.
    """
    return app / "Contents" / "Resources" / "resources" / "desktop.production.toml"


def verify_assets() -> None:
    log("Verifying Desktop assets")
    index = DESKTOP_DIR / ".generated" / "frontend" / "index.html"
    if not index.is_file() or index.stat().st_size == 0:
        raise RuntimeError(f"Desktop assets: missing {index}")

    config_path = shipped_desktop_config(built_app_bundle())
    if not config_path.is_file():
        raise RuntimeError(f"Desktop assets: missing {config_path}")
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    origin = (config.get("cloud") or {}).get("base_url", "").strip()
    if not origin:
        raise RuntimeError(f"Desktop assets: cloud.base_url is empty in {config_path}")
    csp = (config.get("browser") or {}).get("csp_connect_src", "")
    if origin not in csp:
        raise RuntimeError(
            f"Desktop assets: csp_connect_src does not allow {origin}, so the "
            f"packaged WebView would block the Cloud address the app resolves: {csp!r}"
        )
    for path in (DESKTOP_DIR / ".generated" / "frontend" / "assets").glob("*.js"):
        if re.search(
            r"127\.0\.0\.1:\d+/api/v1|localhost:\d+/api/v1",
            path.read_text(encoding="utf-8", errors="ignore"),
        ):
            raise RuntimeError(
                f"Desktop assets: a loopback Cloud base is baked into {path.name}"
            )

    check_fresh(index, [(CLOUD_DIR, ("web",))], "Desktop assets")
    print(f"Desktop assets: PASS (origin {origin} from the packaged config)")


def current_dmg() -> Path:
    """The freshest built DMG.

    The filename embeds the product name and version
    (WT Media_0.1.0_aarch64.dmg -> 起飞_0.1.0_aarch64.dmg), so it is found by glob
    rather than hardcoded: a rename or version bump must not break the script.
    """
    candidates = sorted(
        DMG_DIR.glob("*.dmg"), key=lambda p: p.stat().st_mtime, reverse=True
    )
    if not candidates:
        raise RuntimeError(f"DMG: no *.dmg under {DMG_DIR}")
    return candidates[0]


def verify_dmg() -> None:
    log("Verifying DMG")
    dmg = current_dmg()
    if dmg.stat().st_size == 0:
        raise RuntimeError(f"DMG: empty {dmg}")
    check_fresh(dmg, [(CLOUD_DIR, ("web",)), (DESKTOP_DIR, ("src-tauri",))], "DMG")
    print(f"DMG: PASS {dmg}")


def clean_artifacts() -> None:
    log("Cleaning generated Desktop artifacts")
    targets = [
        DESKTOP_DIR / ".generated" / "frontend",
        CLOUD_DIR / "web" / "dist-desktop",
        DMG_DIR,
        APP_BUNDLE_DIR,
    ]
    for target in targets:
        if target.exists():
            run(["rm", "-rf", str(target)])


def build_dmg() -> None:
    """Let Desktop own version, identity, final sidecar signing and DMG contents.

    The prod identity keeps this local application's existing data directory.
    Without a product tag the provider records an unpublished local version,
    preserving the checked-out runtime configuration and Cloud connection.
    """
    clean_artifacts()
    log("Building Desktop package through its identity/version entry point")
    run([
        sys.executable, str(DESKTOP_DIR / "scripts" / "build-desktop-environment.py"),
        "--environment", "prod", "--profile", "release", "--bundles", "dmg", "--no-sign",
    ], cwd=DESKTOP_DIR)


def rebuild_cloud_dist() -> None:
    log("Regenerating Cloud dist-desktop artifact copy")
    run(["npm", "run", "build:desktop"], cwd=CLOUD_DIR / "web")


def launch_dmg() -> None:
    log("Launching latest DMG")
    dmg = current_dmg()
    close_desktop_app()
    # Mount at a fixed private mountpoint and detach it first: a leftover
    # /Volumes/<product> mount from an earlier run could otherwise be opened
    # instead of the fresh build, and its name is not scripted anywhere.
    if DMG_MOUNT.is_mount():
        run(["hdiutil", "detach", str(DMG_MOUNT)])
        if DMG_MOUNT.is_mount():
            raise RuntimeError(f"Desktop review mount is still mounted: {DMG_MOUNT}")
    DMG_MOUNT.mkdir(parents=True, exist_ok=True)
    run(["hdiutil", "attach", "-mountpoint", str(DMG_MOUNT), str(dmg)])
    if not DMG_MOUNT.is_mount():
        raise RuntimeError(f"DMG did not mount at the private review path: {DMG_MOUNT}")
    apps = sorted(DMG_MOUNT.glob("*.app"))
    if len(apps) != 1:
        raise RuntimeError(
            f"DMG mount: expected one .app under {DMG_MOUNT}, found {[p.name for p in apps]}"
        )
    relative_record = Path("Contents/Resources/versions.json")
    built = built_app_bundle()
    if apps[0].name != built.name:
        raise RuntimeError("mounted Desktop source differs from the finalized build")
    built_record = built / relative_record
    try:
        expected = json.loads(built_record.read_text(encoding="utf-8"))
        mounted = json.loads((apps[0] / relative_record).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RuntimeError("Cannot verify mounted Desktop source record") from error
    if not expected or mounted != expected:
        raise RuntimeError("mounted Desktop source differs from the finalized build")
    print(f"Mounted Desktop source: PASS frontend={mounted.get('frontend_build_version')}")
    # After the mount, before the app opens: the app's own Agent needs the port,
    # and the mounted bundle is the only place the packaged sidecar lives.
    hand_over_agent_port()
    run(["open", str(apps[0])])


def verify_worker() -> None:
    """Refuse a "ready" environment whose Cloud-side jobs have no runner.

    Nothing else in this script can tell the difference: a worker that was never
    started leaves health endpoints green, assets fresh and the DMG launchable
    (CHG-20260930-069 measured exactly that -- a cloud-scope preparation sat
    `pending` for five minutes with every other check passing).
    """
    log("Verifying Cloud worker")
    pid_file = PID_DIR / "worker.pid"
    if not pid_alive(pid_file):
        raise RuntimeError(
            f"Cloud worker: not running (pid file {pid_file}); "
            "start the environment with `bin/control.sh start` before verifying"
        )
    print(f"Cloud worker: PASS pid={pid_file.read_text(encoding='utf-8').strip()}")


def verify_compose_worker() -> None:
    """A healthy API alone cannot drain pending compose tasks."""
    log("Verifying Compose worker")
    pid_file = PID_DIR / "compose-worker.pid"
    if not pid_alive(pid_file):
        raise RuntimeError(f"Compose worker: not running (pid file {pid_file})")
    print(f"Compose worker: PASS pid={pid_file.read_text(encoding='utf-8').strip()}")


def verify_compose_scheduler() -> None:
    """Require a live scheduler launched from the current build."""
    log("Verifying Compose scheduler")
    pid_file = PID_DIR / "compose-scheduler.pid"
    if not pid_alive(pid_file):
        raise RuntimeError(f"Compose scheduler: not running (pid file {pid_file})")
    check_fresh(
        COMPOSE_SCHEDULER_BIN,
        [(CLOUD_DIR, ("cmd/compose-scheduler", "internal", "go.mod", "go.sum"))],
        "Compose scheduler",
    )
    if pid_file.stat().st_mtime_ns < COMPOSE_SCHEDULER_BIN.stat().st_mtime_ns:
        raise RuntimeError("Compose scheduler: stale process; restart after rebuilding")
    print(f"Compose scheduler: PASS pid={pid_file.read_text(encoding='utf-8').strip()}")


def verify_agent() -> None:
    """The Agent endpoint, accepting either of the two providers that can hold it.

    This script's python Agent answers 2xx. The packaged Desktop app's refuses
    callers without the per-launch token Desktop generates, so its correct answer
    to this probe is 401 -- see `http_answers`. Which provider is up is not
    something this check decides; it only refuses to call "nothing listening"
    healthy.
    """
    log("Verifying Local Agent")
    if pid_alive(PID_DIR / "agent.pid"):
        wait_http(f"{AGENT_BASE_URL}/healthz", "Agent")
        return
    if http_answers(f"{AGENT_BASE_URL}/healthz"):
        print(f"Agent: PASS {AGENT_BASE_URL}/healthz (served by the Desktop app)")
        return
    raise RuntimeError(f"Agent: FAIL {AGENT_BASE_URL}/healthz: nothing is listening")


def verify_all() -> None:
    log("Verifying local M2-B environment")
    wait_http(f"{CLOUD_BASE_URL}/api/v1/health", "Cloud")
    verify_agent()
    verify_worker()
    verify_compose_worker()
    verify_compose_scheduler()
    verify_bitbrowser()
    verify_assets()
    verify_dev_servers()
    verify_dmg()


def cmd_status() -> int:
    """Report Cloud/Agent/Worker liveness without changing anything.

    This is the reading behind `bin/control.sh status`. It is deliberately a
    query: it never starts, stops, or waits on anything, so calling it is safe
    on a machine where nothing is running. Prints one line per component and
    returns 1 when any of them is not alive -- and, where the component serves
    one, not answering, so the exit code is usable from a shell (the same verb
    in the other three repositories' `bin/control.sh` has the same contract).

    The worker's `url` is `None`: it is a poller, not a server, so it has no
    endpoint to answer on and its process is the whole of its liveness. Reading
    that as anything but a probe would be inventing a health check it does not
    have.

    The Agent is the one component with two possible providers. After
    `launch-dmg` the port belongs to the packaged app, which runs its own Agent
    there -- so "no pid file, but something answers" is the intended state rather
    than a fault, and the line says who owns it instead of leaving the reader to
    guess from a `pid=-` next to a status. That state prints
    `health=refused owner=desktop`: the app's Agent only talks to callers holding
    the per-launch token Desktop generates, so 401 is its correct answer to this
    probe (`http_answers`). `alive` still reports this script's process
    truthfully -- it is not alive, it just is not the one being asked about.
    """
    log("Local M2-B environment status")
    all_healthy = True
    for name, pid_file, url, entry in (
        ("cloud", PID_DIR / "cloud.pid", f"{CLOUD_BASE_URL}/api/v1/health", None),
        ("agent", PID_DIR / "agent.pid", f"{AGENT_BASE_URL}/healthz", None),
        ("worker", PID_DIR / "worker.pid", None, None),
        ("compose-worker", PID_DIR / "compose-worker.pid", None, None),
        ("compose-scheduler", PID_DIR / "compose-scheduler.pid", None, None),
        ("web-dev", PID_DIR / "web-dev.pid", f"{WEB_DEV_URL}/", WEB_DEV_ENTRY),
        (
            "desktop-dev",
            PID_DIR / "desktop-dev.pid",
            f"{DESKTOP_DEV_URL}/",
            DESKTOP_DEV_ENTRY,
        ),
    ):
        pid_text = (
            pid_file.read_text(encoding="utf-8").strip() if pid_file.exists() else "-"
        )
        alive = pid_alive(pid_file)
        if url is None:
            health = "pid-only"
        elif entry is not None:
            health = "ok" if dev_server_answers(url, entry) else "down"
        else:
            try:
                http_json(url, timeout=2.0)
                health = "ok"
            except Exception:  # noqa: BLE001 - a down probe is a reading, not a failure.
                health = "down"
        served_by_desktop = name == "agent" and not alive and http_answers(url)
        owner = " owner=desktop" if served_by_desktop else ""
        if served_by_desktop:
            # The app's Agent refuses an unauthenticated probe, so `health` above is
            # `down` and would be the wrong reading to print next to `owner=desktop`.
            health = "refused"
        all_healthy = (
            all_healthy
            and health in ("ok", "pid-only", "refused")
            and (alive or served_by_desktop)
        )
        print(
            f"{name}: pid={pid_text} alive={'yes' if alive else 'no'} "
            f"health={health} url={url or '-'}{owner}"
        )
    return 0 if all_healthy else 1


def lsof_listener_pids(port: str) -> list[str]:
    # `-tiTCP:<port>` and `-sTCP:LISTEN` must each stay a single argv element;
    # lsof otherwise treats `:port` as a file path and exits nonzero.
    result = subprocess.run(
        ["lsof", f"-tiTCP:{port}", "-sTCP:LISTEN"],
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in result.stdout.split() if line.strip().isdigit()]


def stop_listener(port: str, label: str) -> None:
    """Kill whatever currently listens on the given port, PID-file or not.

    A stale Cloud/Agent started manually (no PID file) would otherwise survive
    `--force-restart` and keep serving old code.
    """
    for pid in lsof_listener_pids(port):
        try:
            os.kill(int(pid), signal.SIGTERM)
            print(f"{label}: stopped pid {pid} on :{port}")
        except OSError:
            pass


def wait_port_free(port: str, timeout_seconds: float = 10.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if not lsof_listener_pids(port):
            return
        time.sleep(0.3)


def stop_orphan_compose_worker() -> None:
    """Stop a same-Cloud worker whose PID file lives in another review runtime.

    The worker has no port, but holds the Cloud repository's single-instance
    lock. Only the current user's exact Cloud build is eligible for cleanup.
    An unrelated lock holder is reported instead of being killed.
    """
    lock_file = CLOUD_DIR / ".compose" / "compose-worker.lock"
    if not lock_file.exists():
        return
    result = subprocess.run(["lsof", "-t", str(lock_file)], capture_output=True, text=True)
    pids = [int(line) for line in result.stdout.splitlines() if line.isdigit()]
    if not pids:
        return
    if len(pids) != 1:
        raise RuntimeError(f"Compose worker lock has multiple holders: {pids}")
    pid = pids[0]
    detail = subprocess.run(
        ["ps", "-p", str(pid), "-o", "uid=", "-o", "command="],
        capture_output=True,
        text=True,
    ).stdout.strip().split(maxsplit=1)
    if (
        len(detail) != 2
        or not detail[0].isdigit()
        or int(detail[0]) != os.getuid()
        or Path(detail[1].split()[0]).resolve() != COMPOSE_WORKER_BIN.resolve()
    ):
        raise RuntimeError(f"Compose worker lock held by unrecognized process {pid}; inspect it before restart")
    os.kill(pid, signal.SIGTERM)
    deadline = time.time() + 10.0
    while time.time() < deadline and process_alive(pid):
        time.sleep(0.2)
    if process_alive(pid):
        raise RuntimeError(f"Compose worker {pid} did not exit after SIGTERM")
    print(f"compose-worker: stopped orphan pid {pid} holding {lock_file}")


def stop_started() -> None:
    log("Stopping stale Cloud/Agent/Worker processes")
    # First, so the port sweep below is final rather than a race with a supervisor
    # that would start the Agent again.
    close_desktop_app()
    signalled: list[tuple[str, int]] = []
    workers = {"worker", "compose-worker", "compose-scheduler"}
    for name in ["cloud", "agent", "worker", "compose-worker", "compose-scheduler", "web-dev", "desktop-dev"]:
        pid_file = PID_DIR / f"{name}.pid"
        if pid_alive(pid_file):
            pid = int(pid_file.read_text(encoding="utf-8").strip())
            os.kill(pid, signal.SIGTERM)
            signalled.append((name, pid))
            print(f"{name}: stopped pid {pid} from pid file")
            if name in workers:
                continue
        pid_file.unlink(missing_ok=True)
    stop_listener(CLOUD_PORT, "cloud")
    wait_port_free(CLOUD_PORT)
    stop_listener(AGENT_PORT, "agent")
    wait_port_free(AGENT_PORT)
    stop_listener(WEB_DEV_PORT, "web-dev")
    wait_port_free(WEB_DEV_PORT)
    stop_listener(DESKTOP_DEV_PORT, "desktop-dev")
    wait_port_free(DESKTOP_DEV_PORT)
    # Cloud and the Agent are each swept a second time by port above, so a
    # SIGTERM they ignored still gets caught. The worker holds no port and the
    # pid file is gone by now, which makes this wait the only thing standing
    # between "asked to stop" and "did stop" -- and a surviving worker would go
    # on draining queues with nothing left to find it by.
    for name, pid in signalled:
        if name not in workers:
            continue
        deadline = time.time() + 10.0
        while time.time() < deadline and process_alive(pid):
            time.sleep(0.2)
        if process_alive(pid):
            label = "Compose scheduler" if name == "compose-scheduler" else name
            raise RuntimeError(f"{label}: pid {pid} is still running; PID retained")
        (PID_DIR / f"{name}.pid").unlink(missing_ok=True)
    stop_orphan_compose_worker()


def source_commit_epoch(repo_dir: Path, paths: tuple[str, ...] = ()) -> float:
    """Epoch of the newest commit in repo_dir touching `paths` (or the repo HEAD).

    Scoping to the paths that feed a build artifact avoids false staleness from
    unrelated commits (e.g. a skill-sync commit invalidating a DMG).
    """
    cmd = ["git", "-C", str(repo_dir), "log", "-1", "--format=%ct"]
    if paths:
        cmd.append("--")
        cmd.extend(paths)
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = result.stdout.strip()
    return float(out) if out else 0.0


def check_fresh(path: Path, sources: list[tuple[Path, tuple[str, ...]]], label: str) -> None:
    if not path.exists() or path.stat().st_size == 0:
        raise RuntimeError(f"{label}: missing or empty {path}")
    newest_source = max(source_commit_epoch(repo, paths) for repo, paths in sources)
    if path.stat().st_mtime < newest_source:
        raise RuntimeError(
            f"{label}: stale build (mtime {path.stat().st_mtime:.0f} "
            f"< newest source commit {newest_source:.0f})"
        )
    print(f"{label}: fresh")


def verify_login() -> None:
    log("Verifying login smoke")
    username = os.environ.get("WT_MEDIA_LOGIN_USER", "admin")
    password = os.environ.get("WT_MEDIA_LOGIN_PASSWORD", "admin123")
    req = json.dumps(
        {"username": username, "password": password, "replace_existing": True}
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{CLOUD_BASE_URL}/api/v1/auth/login",
        data=req,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        body = json.loads(response.read().decode("utf-8"))
    if body.get("errcode") != 0:
        raise RuntimeError(
            f"Login smoke: FAIL errcode={body.get('errcode')} message={body.get('message')!r}"
        )
    print(f"Login smoke: PASS user={username}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare and verify WT Media M2-B local acceptance environment.")
    parser.add_argument(
        "command",
        choices=["up", "verify", "status", "build-dmg", "launch-dmg", "all", "stop"],
        help="workflow command to execute",
    )
    parser.add_argument(
        "--force-restart",
        action="store_true",
        help="stop stale Cloud/Agent processes before starting",
    )
    return parser.parse_args()


@contextmanager
def shared_environment(command: str):
    if command == "status":
        yield
        return
    if MANAGED_ENVIRONMENT:
        for name in RUNTIME_REPOS:
            require_repo(REPOSITORIES, name)
        if AGENT_OVERRIDE and AGENT_DIR.resolve() != REPOSITORIES["wt-media-agent"]:
            raise WTError("WT_MEDIA_AGENT_SOURCE_DIR is outside the managed worktree mapping")
    owner_file = environment_owner(WORKSPACE_DIR)
    with lock(state_root(WORKSPACE_DIR) / "locks" / "local-environment",
              "shared local environment is in use by another control command"):
        owner = read_receipt(owner_file)
        binding = {"workspace": str(WORKSPACE_DIR), "runtime": str(RUNTIME_DIR.resolve())}
        if owner and owner != binding:
            raise WTError(f"shared local environment belongs to {owner['workspace']} ({owner['runtime']}); "
                          "stop it from that Workspace first")
        if MANAGED_ENVIRONMENT and not owner:
            if command not in {"up", "all"}:
                raise WTError("start the shared local environment from this Workspace first")
            ports = (CLOUD_PORT, AGENT_PORT, WEB_DEV_PORT, DESKTOP_DEV_PORT)
            if any(lsof_listener_pids(port) for port in ports) or any(
                pid_alive(pid_file) for pid_file in PID_DIR.glob("*.pid")
            ):
                raise WTError("shared local services already running without WT ownership; release them first")
        if command in {"up", "all"} and not owner:
            write_receipt(owner_file, binding)
        yield
        if command == "stop":
            if owner and any(lsof_listener_pids(port) for port in (CLOUD_PORT, AGENT_PORT, WEB_DEV_PORT, DESKTOP_DEV_PORT)):
                raise WTError("shared local service is still listening; environment ownership retained")
            owner_file.unlink(missing_ok=True)


def run_workflow(args: argparse.Namespace) -> int:
    if args.force_restart:
        stop_started()
    if args.command in {"up", "all"}:
        run_migrations()
        start_cloud()
        start_worker()
        start_compose_worker()
        start_compose_scheduler()
        start_agent()
        start_web_dev()
        start_desktop_dev()
        verify_bitbrowser()
        if args.command == "all":
            build_dmg()
            rebuild_cloud_dist()
            verify_all()
            verify_login()
            launch_dmg()
    elif args.command == "verify":
        verify_all()
        verify_login()
    elif args.command == "status":
        return cmd_status()
    elif args.command == "build-dmg":
        build_dmg()
        rebuild_cloud_dist()
    elif args.command == "launch-dmg":
        launch_dmg()
    elif args.command == "stop":
        stop_started()
    return 0


def main() -> int:
    args = parse_args()
    try:
        with shared_environment(args.command):
            return run_workflow(args)
    except (subprocess.CalledProcessError, RuntimeError, WTError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
