# Linux User Lifecycle CI/CD Guide

CSV-driven, SSH-key-based Linux user lifecycle management (`present`, `disabled`, `absent`) recreated in `Yogi4157/GitActions` with enhanced safety, multi-group support, sudoers management, and CI/CD linting.

Inspired by `sanjmachina/linux-user-lifecycle-cicd`, adapted so it coexists cleanly with your existing HTTPD, User Management, Ansible Roles, and LVM projects.

## Structure Added

```text
GitActions/
├── .gitignore                                  # Protects private SSH keys, awx-ca.pem, caches
├── .github/workflows/user-lifecycle-ci-cd.yml  # Scoped CI/CD workflow (AWX_LIFECYCLE_JOB_TEMPLATE_ID)
├── data/users.csv                              # Single source of truth for user lifecycle state
├── keys/*.pub                                  # Freshly generated Ed25519 public keys (replace with real user keys before prod)
├── playbooks/
│   ├── manage_users.yml                        # Lifecycle engine (present / disabled / absent)
│   └── test_connectivity.yml                   # SSH + OS facts + sudo escalation check
└── tests/
    ├── csv_to_json.py                          # Converts CSV to JSON with multi-group `groups_list`
    └── validate_users.py                       # Validates schema, names, shells, states, and SSH keys
```

## Improvements Over Upstream

1. **Implemented `sudo_profile: linux_admin`** — Manages `/etc/sudoers.d/<username>` (`NOPASSWD: ALL`, validated with `visudo -cf %s`) and removes it automatically when `sudo_profile: none` or user is `disabled`/`absent`.
2. **Multi-group CSV support** — `tests/csv_to_json.py` parses comma/semicolon/pipe-separated groups into `groups_list` (e.g. `"devops;developers"` or `"devops,developers"`).
3. **Safer disabled-user handling** — Checks `/home/<user>/.ssh/authorized_keys` with `stat` before clearing it so accounts without `.ssh` do not fail.
4. **Proper `.ssh` group ownership** — Preserves each user's primary group instead of forcing `group: root`.
5. **Fresh Ed25519 `.pub` keys** — No external users' keys copied; private keys were immediately discarded.
6. **Flexible target host** — Defaults to `sindhu` (`lifecycle_target_hosts`), working with both `inventory/hosts` and AWX `Linux-Storage-Targets`.
7. **Full CI validation** — Adds `yamllint` and `ansible-lint` alongside `tests/validate_users.py` and `--syntax-check`.
8. **Check-mode safe** — Safe to preview with `--check` and `-e lifecycle_dry_run=true`.

## CSV Schema (`data/users.csv`)

| Column | Valid Values / Rule |
| :--- | :--- |
| `username` | Lowercase POSIX name, unique |
| `full_name` | Non-empty GECOS comment |
| `state` | `present`, `disabled`, or `absent` |
| `groups` | One or more group names (`devops` or `"devops;developers"`) |
| `sudo_profile` | `none` or `linux_admin` |
| `login_shell` | `/bin/bash`, `/bin/sh`, or `/sbin/nologin` |
| `public_key_file` | Repo-relative path to `.pub` file (required for `present`/`disabled`, optional for `absent`) |

## Local Validation & Execution Commands

```bash
# Validate CSV and public keys
python3 tests/validate_users.py

# Test connectivity and sudo escalation on sindhu
ansible-playbook playbooks/test_connectivity.yml

# Dry-run lifecycle report (no changes made)
ansible-playbook playbooks/manage_users.yml -e lifecycle_dry_run=true

# Apply present/disabled states (absent requires explicit approval)
ansible-playbook playbooks/manage_users.yml -e lifecycle_approval=true

# Run against a different host/group
ansible-playbook playbooks/manage_users.yml -e lifecycle_target_hosts=webservers -e lifecycle_approval=true
```

## AWX & GitHub Secret Setup

1. Create an AWX Job Template pointing to `playbooks/manage_users.yml` (Inventory: `Linux-Storage-Targets`, EE: `yuva-custom-EE`, SSH machine credential, Privilege Escalation enabled).
2. Add the numeric Job Template ID as a GitHub Secret:
   ```bash
   gh secret set AWX_LIFECYCLE_JOB_TEMPLATE_ID --repo Yogi4157/GitActions --body "<JOB_TEMPLATE_ID>"
   ```
3. Before granting real SSH logins on `sindhu`, replace the placeholder `.pub` files under `keys/` with each actual user's public key.

## Verification on `sindhu`

```bash
getent passwd tharun ram john ronny jacks jane sarah ravi
getent group devops webadmins angeles secops
sudo ls -la /home/tharun/.ssh/ /etc/sudoers.d/
```
