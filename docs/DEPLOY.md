# Deploying Keel's M4 web build on the home LAN

Status: current (M4 playthrough) | Owner: `ops` | Date: 2026-12-31

## Summary

Keel's M4 browser build runs as the systemd `--user` unit `keel-web.service` on
the home host `powerdesk`, bound to `192.168.100.204:8794`. The page is plain
HTTP on the home LAN only, with no authentication, no public endpoint and no
router port-forward. Deploys use a versioned release directory with a `current`
symlink; rollback is a symlink flip plus a service restart. Served commit:
`00341f2` (`dist/keel.wasm` sha256
`e4ace1b47e7c54931072d46ab63b528d8f8ef843d3529938a7341b4f84ad9ef8`,
`dist/game.kpak` sha256
`02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0`).

## Committed `dist/` release artifact

The five-file browser bundle (`dist/index.html`, `dist/style.css`,
`dist/glue.js`, `dist/keel.wasm`, `dist/game.kpak`, ~2.19 MiB total) is
committed at release commits rather than gitignored, so static consumers can
pin a commit SHA and sync `dist/` without building. The showcase sync
(`sync.toml` `[repos.keel]` with `strip_prefix = "dist"`) pins such a release
commit.

`tools/build_web.sh` is deterministic at this toolchain: rebuilding from a
release commit reproduces the committed bytes, matching the served `00341f2`
digests above. Check with:

```bash
sha256sum dist/keel.wasm dist/game.kpak
# e4ace1b47e7c54931072d46ab63b528d8f8ef843d3529938a7341b4f84ad9ef8  dist/keel.wasm
# 02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0  dist/game.kpak
```

`dist/` contains no secrets or env files; after changing `web/` or engine code
that should ship, run `./tools/build_web.sh`, commit the refreshed `dist/`
with the change, and update the digests above if they moved.

## Host facts and port

- Host: home host (`powerdesk`), user `dave`, LAN IP `192.168.100.204`,
  subnet `192.168.100.0/24`; `Linger=yes` (observed 2026-12-31).
- Port: **8794**, the lowest free port in the project range 8791-8799 after
  registered 8791 (chess-trainer), 8792 (towerrpg) and reserved 8793 (restore
  drills). Proven free in the host namespace with
  `systemd-run --user --wait --pipe --collect /bin/ss -ltn`.
- Registry: `projects.keel.services` entry `keel-web` / `keel-web.service` /
  port 8794 in `Qwarkster/agents` `system/config/org.json` (PR #1933).
- State: `/home/dave/.local/share/keel-web/{releases/<sha>,current,logs/}`.
  journald is not running on powerdesk; the unit appends to
  `/home/dave/.local/share/keel-web/logs/keel-web.log`.

## Delivered infrastructure files

- `deploy/systemd/keel-web.service` - hardened user unit (`NoNewPrivileges`,
  `PrivateTmp`, `ProtectSystem=strict`, `ProtectHome=read-only`, `UMask=0077`,
  `Restart=always`, `RestartSec=5`, `StartLimitBurst=5`, resource caps).
- `docs/DEPLOY.md` - this file.

## Install and deploy (operator host; no sudo for user units)

The agent sandbox sees a private `/home/dave/.local/share` and cannot reach the
user bus directly, so host state and unit commands run through
`systemd-run --user --wait --pipe --collect <cmd>`.

### 1. Build and stage a release

```bash
set -e
cd /home/dave/projects/keel
SHA=$(git rev-parse origin/main)          # 00341f2 at 2026-12-31
./tools/build_web.sh                      # builds dist/ from origin/main
STATE=/home/dave/.local/share/keel-web
systemd-run --user --wait --pipe --collect /bin/mkdir -p \
  "$STATE/releases/$SHA" "$STATE/logs"
systemd-run --user --wait --pipe --collect /bin/bash -c "
  set -e
  install -d -m 0700 '$STATE/releases/$SHA/dist' '$STATE/releases/$SHA/deploy/systemd'
  install -m 0600 '$PWD'/dist/* '$STATE/releases/$SHA/dist/'
  install -m 0600 '$PWD'/tools/serve.py '$STATE/releases/$SHA/serve.py'
  install -m 0644 '$PWD'/deploy/systemd/keel-web.service '$STATE/releases/$SHA/deploy/systemd/keel-web.service'
  chmod 0700 '$STATE/releases/$SHA/dist'
  ln -sfn 'releases/$SHA' '$STATE/current.tmp'
  mv -Tf '$STATE/current.tmp' '$STATE/current'
"
```

`StandardOutput=append:` opens `logs/keel-web.log` before `ExecStartPre` runs,
so `/home/dave/.local/share/keel-web/logs` must exist in the host namespace
before the first start. Keep prior release directories for rollback; never use
the mutable checkout as the running release.

### 2. Install and start the user unit

```bash
STATE=/home/dave/.local/share/keel-web
systemd-run --user --wait --pipe --collect /bin/install -m 0644 \
  "$STATE/current/deploy/systemd/keel-web.service" \
  /home/dave/.config/systemd/user/keel-web.service
systemd-run --user --wait --pipe --collect /bin/systemctl --user daemon-reload
systemd-run --user --wait --pipe --collect /bin/systemctl --user enable --now keel-web.service
```

Linger is required for boot/logout survival: `loginctl show-user dave -p Linger`
(`Linger=yes`); operator runs `loginctl enable-linger dave` once if it reports
`no`. Never use sudo for user units.

### 3. Verify the real listener and responses

```bash
systemd-run --user --wait --pipe --collect /bin/systemctl --user is-enabled keel-web.service
systemd-run --user --wait --pipe --collect /bin/systemctl --user is-active keel-web.service
systemd-run --user --wait --pipe --collect /bin/ss -ltnp | grep ':8794'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' http://192.168.100.204:8794/
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' http://192.168.100.204:8794/keel.wasm
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' http://192.168.100.204:8794/glue.js
```

Expect 200 `text/html` for `/`, 200 `application/wasm` for `/keel.wasm`
(the M4 build renamed the M0 `keel_web.wasm` asset to `keel.wasm`;
`web/glue.js` fetches `keel.wasm` and `game.kpak`), and 200
`text/javascript` for `/glue.js`. Also check `/game.kpak` returns 200.

## Rollback and stop

```bash
STATE=/home/dave/.local/share/keel-web
# Roll back to a prior release directory:
systemd-run --user --wait --pipe --collect /bin/bash -c "
  ln -sfn 'releases/<prior-sha>' '$STATE/current.tmp' && mv -Tf '$STATE/current.tmp' '$STATE/current'
"
systemd-run --user --wait --pipe --collect /bin/systemctl --user restart keel-web.service
# Stop and disable:
systemd-run --user --wait --pipe --collect /bin/systemctl --user disable --now keel-web.service
```

Re-run the probes in section 3 after every rollback. Unit edits require
`systemctl --user daemon-reload` and a restart.

## Firewall, trust boundary and limits

- UFW on powerdesk is disabled (`/etc/ufw/ufw.conf` `ENABLED=no`, 2026-12-31), so
  no rule is needed while it stays off. If UFW is enabled, the human adds
  home-subnet-only rules after `sudo ufw allow 22/tcp`:
  `sudo ufw allow from 192.168.100.0/24 to any port 8794 proto tcp`. Never
  world-open or router port-forward.
- This service is unauthenticated household-LAN HTTP (same trust boundary as
  chess-trainer): plain HTTP, explicit LAN bind, no TLS, no public endpoint, no
  tunnel/Funnel and no secrets.
- Host-side probes prove the listener and responses; cross-device playtest from
  another LAN browser, `sudo ufw status verbose` and reboot/linger confirmation
  remain human/operator steps. Follow the org LAN runbook (`Qwarkster/agents`
  `docs/lan-service-runbook.md`).
