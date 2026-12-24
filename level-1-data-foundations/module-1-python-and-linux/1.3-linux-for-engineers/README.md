# 1.3-linux-for-engineers

Capstone work for **fde-capstone-lavanya-kannan** - 1.3-linux-for-engineers

## Tasks

- [X] Complete assignment
- [X] Add notes
- [X] Submit for review

## What it does

One command turns a clean Ubuntu server into a running, secured and monitored service.

```bash
sudo bash setup.sh
```

## Why this is useful

When a team puts an app on a client's server, nobody types 20 commands by hand. A script does it, so every server is set up the same way and the steps can be reviewed. This project does that for a small internal service that tells developers whether a Python package version has known security problems. It reads live data from PyPI.

## What setup.sh does

1. Creates a service user, `pkgcheck`, that nobody can log in as.
2. Creates the folders, copies the app and sets the owners and permissions.
3. Creates the settings file with environment variables and a new random token.
4. Starts the app with systemd, and schedules a health check every 5 minutes.
5. Runs the health check. Exit code 0 means healthy, 1 means something failed.

It is safe to run again: it keeps the existing user, settings and token.

## Run it on a server

Needs Ubuntu 22.04 or later, with internet access for the package lookups.

```bash
git clone https://github.com/GWC-Madhu/fde-capstone-lavanya-kannan
cd fde-capstone-lavanya-kannan/level-1-data-foundations/module-1-python-and-linux/1.3-linux-for-engineers
sudo bash setup.sh
sudo bash check_package.sh flask 2.0.1   # ask the live service a question
sudo bash health_check.sh                # check it at any time
systemctl status pkgcheck                # is it running?
journalctl -u pkgcheck-health -n 20      # results of the scheduled checks
sudo bash cleanup.sh                     # remove everything
```

It also runs in Google Colab, where you are already root and don't need `sudo`. Colab has no systemd, so there the app starts in the background, without restarts or scheduled checks.

## Permissions

| Path | Owner | Mode | Why |
|---|---|---|---|
| `/opt/pkgcheck` | root:pkgcheck | 750 | The app can read its code but not change it |
| `/etc/pkgcheck/app.env` | root:pkgcheck | 640 | Only root and the app can read the token |
| `/var/log/pkgcheck` | pkgcheck:pkgcheck | 750 | The app can write its logs |

## Files

| File | Job |
|---|---|
| `setup.sh` | Sets up the server |
| `health_check.sh` | 8 checks, with PASS or FAIL for each |
| `check_package.sh` | Asks the running service about one package |
| `cleanup.sh` | Removes the service, its user and its files |
| `app/app.py` | The service itself, Python standard library only |
| `systemd/` | Start at boot, restart after a crash, scheduled health check |
| `.github/workflows/topic-1.3-linux.yml`, at the top of the repository | Tests everything on a new virtual machine for each pull request |

## Syllabus topics

| Topic | Where |
|---|---|
| File system | `/opt` for the app, `/etc` for settings, `/var/log` for logs |
| Users and permissions | Steps 1 and 2 of `setup.sh` |
| Process monitoring | `health_check.sh`, systemd restarts and the 5-minute timer |
| Shell scripting | Functions, conditions, a loop and exit codes in the scripts |
| Environment variables | `app.env`, read by systemd and used by `app.py` |

## Tested

`results/clean-vm-test.txt` is the output from a new Ubuntu 24.04 virtual machine on 24 December 2026. It covers the first setup, a second setup, a killed app that systemd restarted, and a wrong permission that the health check caught.

## Limits

- The service listens only on `127.0.0.1`, inside the server. To open it to other machines, put a web server with HTTPS, such as nginx, in front.
- A failed scheduled check is recorded in the system log. It does not send an alert.
- The log file is not rotated, so a busy server would also need `logrotate`.

## Notes: what I learned

- **Service users limit damage.** The app runs as `pkgcheck`, so an attacker who breaks into it does not get root.
- **Permissions are three numbers.** Read is 4, write is 2 and execute is 1. In 640, the owner reads and writes, the group reads, and others get nothing.
- **Folder permissions matter too.** Even if the settings file becomes 644, other users still cannot reach it, because its folder is 750.
- **A running process is not proof of health.** The app must also answer its URL with code 200.
- **Settings stay outside the code.** The same app can run on a test or live server with a different `app.env`.
- **A setup script should be safe to run twice.** It checks what exists before it creates anything.

## References

- [systemd service files](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- [Bash manual](https://www.gnu.org/software/bash/manual/bash.html)
- [PyPI JSON API](https://docs.pypi.org/api/json/)
