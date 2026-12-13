# lwojcik.debian_server_base

[![Build status](https://ci.appveyor.com/api/projects/status/lvkm0ew1grt9ggc7/branch/main?svg=true)](https://ci.appveyor.com/project/lwojcik/ansible-collection-debian-server-base/branch/main)

The first steps on a new Debian server: ask for its details, check that it is safe to start, set up the base system and create your admin user. Supported: Debian 13 (trixie), ansible-core 2.21 or newer.

It does not harden SSH or set up a firewall. [`lwojcik.debian_hardening`](https://github.com/lwojcik/ansible-collection-debian-hardening) does, and its `ssh` role can move the connection to the user created here.

## Install

In `requirements.yml`:

```yaml
collections:
  - name: lwojcik.debian_server_base
    version: 0.1.1
```

Then `ansible-galaxy install -r requirements.yml`.

## Use

One inventory file per server, written from your answers on the first run. Run it with `ansible-playbook -i inventory setup.yml -e target=web1`.

```yaml
- name: Ask for the server's details
  hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - name: Set up the inventory
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.inventory

- name: Set up the server
  hosts: "{{ target }}"
  gather_facts: false
  become: "{{ server_base_become | default(false) }}"
  tasks:
    - name: Check the connection
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.connection

    - name: Set up the base system
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.base

    - name: Create the admin user
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.admin_user
```

To go on and connect as the admin user on a new port, with the `ssh` role of `lwojcik.debian_hardening`:

```yaml
    - name: Use sudo from here on
      ansible.builtin.set_fact:
        server_base_become: true

    - name: Harden SSH and move to the admin user
      ansible.builtin.include_role:
        name: lwojcik.debian_hardening.ssh
      vars:
        hardening_ssh_ports: ["{{ ssh_port }}"]
        hardening_ssh_switch: true
        hardening_ssh_switch_user: "{{ admin_user }}"
        hardening_ssh_switch_become_password: "{{ server_base_admin_password | default('') }}"

    - name: Lock root and the provider's login
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.admin_user
        tasks_from: retire_initial_user

    - name: Save the new connection
      ansible.builtin.include_role:
        name: lwojcik.debian_server_base.inventory
        tasks_from: write
      vars:
        server_base_inventory_complete: true
```

The `connection`, `base` and `admin_user` roles can be tried with `--check`. It changes nothing, so on a new server it can't confirm an unknown host key or install a missing Python: run without it first if SSH or the connection check stops there. Some steps that depend on packages or users not yet there are skipped.

## Inventory keys

The `inventory` role saves these for each server, and the other roles read them.

| Key | Meaning |
|---|---|
| `ansible_host`, `ansible_user`, `ansible_port` | The connection to use now |
| `initial_user`, `initial_port` | The login the provider gave you |
| `admin_user`, `ssh_port` | The user and port to end up with |
| `server_hostname` | Hostname or FQDN |
| `bootstrap_complete` | Whether setup has finished once |

Anything else you add to a server's file is kept when it is rewritten.

## Roles

### `inventory`

Asks for each detail that is neither given with `-e` nor saved, checks the answers and writes `<name>.yml` next to your other inventory files. Run it on `localhost`. `tasks_from: write` saves the file again from the server's play, including values changed with `-e`.

| Variable | Default | Meaning |
|---|---|---|
| `server_base_inventory_name` | `target` | The server's name |
| `server_base_inventory_extra_questions` | `[]` | Questions of your own: `name`, `prompt`, and optionally `default`, `label`, `match` and `fail_msg` |
| `server_base_inventory_extra` | `{}` | More keys to keep, each with the expression that gives its value in `tasks_from: write` |
| `server_base_inventory_confirm` | `true` | Show the answers and ask before saving |
| `server_base_inventory_ssh_key` | `ssh_private_key`, else `~/.ssh/id_ed25519` | Private key that must exist |
| `server_base_inventory_key_types` | ed25519 | Accepted types of that key |
| `server_base_inventory_reserved_ports` | common service ports | Ports the new SSH port must not be |
| `server_base_inventory_questions`, `server_base_inventory_file`, `server_base_inventory_header` | | See [defaults](roles/inventory/defaults/main.yml) |

### `connection`

Checks the SSH port answers, confirms an unknown host key, installs Python if missing and runs pre-flight checks. It sets `server_base_become`, `server_base_trusted_ips_effective` (the listed addresses plus yours) and `server_base_other_firewalls`. `tasks_from: trusted_ips` only works out the addresses, and `tasks_from: stop_other_firewalls` stops the conflicting firewalls, right before you turn yours on.

| Variable | Default | Meaning |
|---|---|---|
| `server_base_trusted_ips` | `trusted_ips`, else `[]` | Addresses to trust besides yours |
| `server_base_confirm_host_key` | `true` | Ask before trusting an unknown server |
| `server_base_preflight` | `true` | Run the pre-flight checks |
| `server_base_preflight_confirmed` | `false` | Skip their confirmations |
| `server_base_preflight_listeners` | `true` | Ask before going on when services listen publicly and ufw is not active |
| `server_base_preflight_firewalls` | `[firewalld]` | Conflicting firewall services |

### `base`

Upgrades the system and reboots if needed, installs a few packages, sets hostname, timezone and locale, and turns off LLMNR and multicast DNS.

| Variable | Default | Meaning |
|---|---|---|
| `server_base_enabled` | `true` | `false` makes the role do nothing |
| `server_base_upgrade_packages` | until `bootstrap_complete` | Upgrade every package |
| `server_base_reboot` | `true` | Reboot right away when the upgrade needs it |
| `server_base_packages` | `sudo`, `ca-certificates`, `curl`, `locales`, `needrestart` | Packages to install |
| `server_base_extra_packages` | `[]` | More of your own |
| `server_base_needrestart_auto` | `true` | Restart services after upgrades without asking |
| `server_base_purge_unused` | `true` | Remove unneeded packages and leftover configuration |
| `server_base_hostname` | `server_hostname` | Empty keeps the current one |
| `server_base_timezone` | `UTC` | Empty keeps the current one |
| `server_base_locale` | `en_US.UTF-8` | Empty keeps the current one |
| `server_base_timesync` | `true` | Use `systemd-timesyncd` |
| `server_base_disable_llmnr` | `true` | Turn off LLMNR and multicast DNS |

### `admin_user`

Creates a user in the `sudo` group with your keys and a password, and makes sudo ask for it. `tasks_from: retire_initial_user` locks root and locks or deletes the provider's login; it stops if the admin user could not use sudo.

| Variable | Default | Meaning |
|---|---|---|
| `server_base_admin_enabled` | `true` | `false` makes the role do nothing |
| `server_base_admin_user` | `admin_user` | The user |
| `server_base_admin_keys` | your `~/.ssh/id_ed25519.pub` | Public keys it logs in with |
| `server_base_admin_exclusive_keys` | `true` | Remove its other keys |
| `server_base_admin_groups` | `[]` | Groups besides `sudo` |
| `server_base_admin_password` | `""` | Sudo password; empty asks when the user is created |
| `server_base_admin_reset_password` | `false` | Set a new password for an existing user |
| `server_base_admin_password_min_length` | `12` | Shortest password accepted at the prompt |
| `server_base_admin_remove_nopasswd` | `true` | Remove sudo rules that skip the password |
| `server_base_initial_user` | `initial_user` | The provider's login |
| `server_base_remove_initial_user` | `false` | Delete it with its home directory instead of locking it |
| `server_base_lock_root` | `true` | Lock root's password |

## License

MIT
