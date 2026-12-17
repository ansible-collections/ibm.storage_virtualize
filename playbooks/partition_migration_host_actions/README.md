# Automated Host-Side Actions for Partition Migration

## Table of Contents

- [Objective](#objective)
- [Prerequisites](#prerequisites)
- [Playbooks](#playbooks)
- [Configuration](#configuration)
  - [Inventory](#inventory)
  - [Variables](#variables)
- [How It Works](#how-it-works)
- [Ansible Logging](#ansible-logging)
- [Extending to New Operating Systems](#extending-to-new-operating-systems)
- [Authors](#authors)


## Objective

This Ansible playbook suite automates **host-side actions** required while migrating storage partitions from one IBM FlashSystem to another.
It continuously monitors partition migration events on the FlashSystems and performs the appropriate actions on mapped hosts (Linux / Windows / ESXi / AIX) to ensure paths are properly discovered, rescanned, and validated before commit or rollback.
Supported host protocols are **FC**, **iSCSI**, **NVMe-FC** and **NVMe-TCP** (NVMe on ESXi).

## Prerequisites

### Controller Requirements

- IBM Storage Virtualize Ansible Collection plugins **v2.7.4 or above** must be installed.
- The Ansible controller machine must have **Python 3.10+**.

### Target Host Requirements

#### Common

- All remote hosts must have **Python 3.8+**.
- Ensure:
  - **Zoning** is present between the host and the **target FlashSystem** (for FC).
  - **IP connectivity** is available between the host and the **iSCSI target** (for iSCSI).
  - **IP connectivity** is available between the host and the **NVMe-TCP target** (for NVMe-TCP).

#### Windows Hosts

- Must have either:
  - `sshpass`, or  
  - `winRM` utility installed.
- SSH access must be set up between the Windows host and the Ansible controller.
- Playbooks use **PowerShell** and require **Administrator** privileges.
- **Microsoft iSCSI Initiator Service** must be installed and running.

#### Linux Hosts

- `rescan-scsi-bus.sh` (package `scsitools`) installed.
- Multipath utilities (e.g. `multipath`, `multipathd`) installed and configured.
- Playbooks use `rescan-scsi-bus.sh`, which requires **root** privileges.
- `iscsiadm` installed and available in `PATH`.

#### ESXi Hosts (NVMe-FC / NVMe-TCP)

- SSH access to the ESXi host as a user able to run `esxcli`, **root** privileges required.
- NVMe adapters present and online:
  - **NVMe-FC**: FC with NVMe support (transport `FC` in `esxcli nvme adapter list`).
  - **NVMe-TCP**: NVMe-over-TCP adapter enabled with a VMkernel NIC reachable to the target IPs (transport `TCP`).
- The ESXi **Host NQN** (`esxcli nvme info get`) must match the NQN of the host object on the FlashSystem.

#### AIX Hosts

- The **`ibm.power_aix`** Ansible collection must be installed on the Ansible controller (used for `fcstat`, `mpio`, `devices` and `bootlist` modules).
- For **iSCSI**, the discovery policy of the `iscsiN` device (`lsattr -El iscsi0 -a disc_policy`) depends on the disk type:
  - **Data-only disk**: `disc_policy=file`, and `/etc/iscsi/targets` must contain an entry for every target portal (`<ip> 3260 <target iqn>`).
  - **SAN boot disk**: `disc_policy=odm`, and `lsiscsi` must list every target portal.
  
  The playbook only warns when the policy does not match or a portal is missing; it does not change the policy or add entries.
  A SAN boot host fails the play when `lsiscsi` returns no targets, or when none of the FlashSystem target portals appear in it. If only some portals are missing, it only warns.
  If the disk type cannot be detected, the disk is treated as data-only.
- For **SAN boot** hosts, `rootvg` and the boot logical volume (the LV of type `boot` in `rootvg`, usually `hd5`) must reside on the MPIO hdisk being migrated.
  Hosts that are not SAN boot are detected automatically and the bootlist update is skipped.

### FlashSystem Requirements

- **iSCSI**
  - Host-type **portset** must be configured with data IPs.
  - The user can either:
    - Provide specific IPs in `inventory.ini`, or
    - Let the playbook perform discovery/login on **all IPs** present in the portset.
- **FC**
  - Host should be correctly zoned at switch.
- **NVMe-FC**
  - Host should be correctly zoned at switch.
  - The parameters `ansible_nvme_fc_target_port_map` and `ansible_nvme_fc_adapter` in `inventory.ini` are optional and **not mutually exclusive**. The user can provide any of them, all of them, or none.
  - Any parameter not provided is detected automatically:
    - Target WWNN/WWPN map: fetched from the FlashSystem.
    - Adapter: detected from the ESXi host.
- **NVMe-TCP**
  - Host-type **portset** must be configured with data IPs.
  - The parameters `ansible_nvme_tcp_ips`, `ansible_nvme_tcp_adapter` and `ansible_nvme_tcp_port` in `inventory.ini` are optional and **not mutually exclusive**. The user can provide any of them, all of them, or none.
  - Any parameter not provided is detected automatically:
    - IPs: the playbook performs discovery/connect on **all IPs** present in the portset.
    - Adapter: detected from the ESXi host.
    - Port: defaults to `4420`.

> [!NOTE]
> - The playbooks **do not** create portsets or assign IPs to portsets.
> - The same framework supports hosts using **FC**, **iSCSI**, **NVMe-FC**, **NVMe-TCP**, or a combination.

## Playbooks

The main files in this directory are:

- `main.yml`  
  Entry-point playbook. Monitors partition migrations and orchestrates all other playbooks.
  Usage: ```ansible-playbook main.yml -i inventory.ini```

- `inventory.ini`  
  Defines:
  - `application_server` (or other host groups): hosts mapped to FlashSystems
  - `flash_systems`: FlashSystems to monitor for migration events

- `vars.yml`  
  User-tunable parameters controlling behavior (min paths, deployment type, inventory path, log path, etc.).

- `host_identification.yml`  
  Identifies hosts mapped to a migrating partition, and determines OS (Linux / Windows / AIX / others).

- `discover_multipath_devices.yml`
  Performs device and multipath discovery (e.g. iSCSI login, SCSI rescan, multipath detection) on target hosts.

- `rescan_multipath_devices.yml`  
  Handles `host_rescan_requested` events by rescanning devices and refreshing multipath information on mapped hosts.

- `verify_multipath_devices.yml`  
  For `commit_or_rollback` events, verifies active path counts per device and per node, and checks compliance with `min_active_path`.
  > Currently supports **Linux** and **AIX** (FC and iSCSI) and **ESXi** (NVMe-FC / NVMe-TCP).

- `aix_host_actions.yml` (AIX only)
  Unified playbook handling AIX post-migration host actions:
  - **SAN boot disk detection** (always runs first): reports `SAN_BOOT_RESULT host=<name> is_san_boot=<True|False> disks=<list>`.
    With `stage=detect` only this detection runs, with no changes on the host (used by `discover_multipath_devices.yml`).
  - **Bootlist update** (for SAN boot disks with `rootvg` + boot logical volume (type `boot`) on FC/iSCSI MPIO disks):
    - At `stage=rescan`: updates bootlist with up to 2 enabled source paths plus target paths (up to 5 total).
    - At `stage=commit`: updates bootlist with up to 5 enabled target paths.
  - **Source path removal** (at `stage=commit` only):
    - Removes `Failed` source-side MPIO paths (`rmpath -d`) while ensuring the last `Enabled` path on any disk is never removed.

- `iscsi_logout.yml`
  Handles iSCSI logout actions for appropriate scenarios (e.g. cleanup after migration / rollback).

- `discover_nvme_devices.yml`
  Discovers and connects NVMe subsystems on **ESXi** hosts using `esxcli nvme fabrics discover/connect`, then verifies controllers and namespaces.
  Takes `connection_type` (`nvme_fc` or `nvme_tcp`) as an extra variable.

- `nvme_tcp_disconnect.yml`
  After a migration is committed, disconnects the **source** system's NVMe-TCP controllers on ESXi hosts.

- `test_and_rescan_hosts.yml`
  Helper playbook to test connectivity and perform host-side rescans where needed.

## Configuration

### Inventory

`inventory.ini` defines the hosts and FlashSystems with their access credentials.

#### Example – FC

```
[application_server]
linux1 ansible_host=x.x.x.x ansible_user=root ansible_ssh_pass=password ansible_connection=ssh
windows1 ansible_host=x.x.x.x ansible_user=Administrator ansible_ssh_pass=password ansible_connection=ssh ansible_shell_type=cmd
aix1 ansible_host=x.x.x.x ansible_user=root ansible_ssh_pass=password ansible_connection=ssh

[flash_systems]
fs1 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
fs2 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
```

#### Example – iSCSI
```
[application_server]
win1   ansible_host=x.x.x.x ansible_user=admin ansible_ssh_pass=password ansible_connection=ssh ansible_shell_type=cmd ansible_iscsi_ips='["x.x.x.x","x.x.x.x"]'
linux1 ansible_host=x.x.x.x ansible_user=root  ansible_ssh_pass=password ansible_connection=ssh ansible_iscsi_ips='["x.x.x.x","x.x.x.x"]'
linux2 ansible_host=x.x.x.x ansible_user=root  ansible_ssh_pass=password ansible_connection=ssh

[flash_systems]
fs1 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
fs2 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
```
#### Example – NVMe (ESXi)

All NVMe-specific variables are optional. If omitted (or empty), values are auto-detected from the ESXi host / FlashSystem.

> [!IMPORTANT]
> `ansible_nvme_fc_target_port_map` is **optional**. If omitted, target WWNN/WWPN mappings are auto-detected from the FlashSystem.
> However, **if manually specified**, it completely overrides auto-detection and must contain **at least one WWNN → WWPN pair for every target node** (format `{wwnn: [wwpn, ...]}`).
> Paths are only discovered for the WWPNs listed, so omitting a node from a manually provided map will result in no paths for that node and verification against `min_active_path` will fail.

```
[application_server]
# NVMe-FC (one WWNN entry per target node, each with at least one WWPN)
esxi1 ansible_host=x.x.x.x ansible_user=root ansible_ssh_pass=password ansible_connection=ssh ansible_nvme_fc_adapter=vmhba69 ansible_nvme_fc_target_port_map='{"0x500507681200369B":["0x500507681219369C","0x50050768121A259A"],"0x5005076812003699":["0x5005076812293699","0x50050768121B3598"]}'

# NVMe-TCP
esxi2 ansible_host=x.x.x.x ansible_user=root ansible_ssh_pass=password ansible_connection=ssh ansible_nvme_tcp_adapter=vmhba65 ansible_nvme_tcp_ips='["x.x.x.x","x.x.x.x"]' ansible_nvme_tcp_port=4420

# Minimal (everything auto-detected)
esxi3 ansible_host=x.x.x.x ansible_user=root ansible_ssh_pass=password ansible_connection=ssh

[flash_systems]
fs1 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
fs2 ansible_host=x.x.x.x ansible_user=superuser ansible_password=password
```

### Variables

All user-configurable parameters are defined in vars.yml:
| Parameter            | Description                                                                                             |
| -------------------- | --------------------------------------------------------------------------------------------------------|
| `min_active_path`    | Minimum required active paths per node-to-host for all devices. Use 0 to skip auto commit of migration. |
| `hosts_name`         | Host group name from `inventory.ini` (e.g., `application_server` or `localhost`)                        |
| `deployment_type`    | `1`: Localhost; `2`: Ansible Tower  (or other central controller).                                      |
| `io_stability_time`  | Wait time (in seconds) to ensure I/O stability before validation/commit.                                |
| `aix_path_failure_wait_time` | AIX only. Wait time (in seconds) at commit for AIX to mark the source paths as failed, before they are removed. |
| `inventory_file`     | Path to the inventory file (e.g. inventory.ini).                                                        |
| `logpath`            | Path to store log files (update logrotate configuration if using a custom directory).                   |
| `temp_file_location` | Directory to store temporary files during script execution.                                             |
  
  
## How It Works

These playbooks monitor partition migration status on FlashSystems and trigger host-side actions to keep paths consistent and compliant.

>[!NOTE]
>The framework supports at least the following migration events:
> - `host_rescan_requested`
> - `commit_or_rollback`

>[!WARNING]
>The solution uses rescan-scsi-bus.sh on Linux and `cfgmgr` / device configuration on AIX.
>This can impact I/O for other volumes mapped to the same host.
>Carefully choose when to run the playbook (e.g. outside critical peak load).

>[!WARNING]
>On AIX, `aix_host_actions.yml` (at `stage=commit`) permanently deletes source paths (`rmpath -d`).
>It runs only after the `commit_or_rollback` event is fixed.
>Only `Failed` source paths are removed, and the last `Enabled` path of a disk is never removed.

### Event Handling Workflow

Monitoring / Dispatch (main.yml)-
Continuously queries FlashSystems for active partition migrations.
Identifies migration events and mapped hosts using host_identification.yml.
For each event, dispatches the appropriate helper playbook.

`host_rescan_requested`-
- Dispatches the appropriate playbook based on the host connection protocol:
  - **FC**: Triggers `rescan_multipath_devices.yml` to perform SCSI bus rescan and multipath refresh.
  - **iSCSI**: Triggers `discover_multipath_devices.yml` to perform iSCSI target discovery, login, SCSI rescan, and multipath refresh.
  - **NVMe (NVMe-FC / NVMe-TCP)**: Triggers `discover_nvme_devices.yml` on ESXi hosts to run discover and connect on target system.
  - **AIX hosts**: once the event is fixed, the target FlashSystem port details (node, WWPNs, IQN) are saved to vmd_output.json
  and aix_host_actions.yml is run with stage=rescan (up to 2 source + remaining target paths, 5 in total) for SAN boot disks.

- Retries the rescan/discovery workflow up to 5 times if `hosts_discovery_status` is not `ready`.

`commit_or_rollback`-
- Triggers verify_multipath_devices.yml on Linux, ESXi (NVMe) and AIX hosts.
- Verifies path counts per device, per node.
- Compares results against min_active_path configured in vars.yml.
- If all devices are compliant and min_active_path > 0:
- The playbook can auto-commit the migration on FlashSystem.
- After the commit, iscsi_logout.yml logs out of the source system for iSCSI hosts, and nvme_tcp_disconnect.yml disconnects the source system's controllers for NVMe-TCP hosts.
- AIX hosts: after the commit event is fixed, aix_host_actions.yml is run with stage=commit (bootlist updated to up to 5 target paths and failed source paths cleaned up).

`If validation fails`-
- The partition migration is not auto-committed, and details are logged for manual inspection.
- Skip Conditions for commit_or_rollback
- The commit_or_rollback event will be skipped if any of the following is true:
- Deployment type is set to 1 (localhost) but the partition has multiple hosts mapped.
- The number of detected hosts on FlashSystem does not match the hosts defined in the inventory.
- The partition includes hosts with unsupported operating systems.
- No host is mapped to the migrating partition.

>[!NOTE]
>By default, auto-commit is disabled by setting min_active_path = 0.
>Fixing commit_or_rollback events and auto-committing will delete the partition from the source copy.

>[!NOTE]
>NVMe-FC and NVMe-TCP are supported on **ESXi** hosts only.
>Adapters, target ports and IPs are detected automatically, or can be set in `inventory.ini` (see [Example – NVMe (ESXi)](#example--nvme-esxi)).

Monitor:
Ansible output for event handling and decisions.
Logs written to the configured logpath (if any).

## Ansible Logging
To enable Ansible logging, set the following environment variable on the controller:
```
export ANSIBLE_LOG_PATH=/var/log/ansible.log
```
You can customize the path if needed; ensure the directory exists and has appropriate permissions.

## Extending to New Operating Systems
To support additional operating systems, add OS-specific blocks to the following playbooks:
- host_identification.yml
  - Currently supports Linux, Windows, ESXi and AIX.
  - For a new OS, ensure it can be identified (e.g. via facts or custom conditions).
  - Provide host identifiers in the desired format, for example:

    FC Example
    ```
    fc_host_wwpns_upper: [
      "10000090FAA0B824",
      "10000090FAA0B825"
    ]
    ```

    iSCSI Example
    ```
    iscsi_ips: [
      "10.10.10.14",
      "10.10.10.15",
      "10.10.10.16",
      "10.10.10.17"
    ]
    iscsi_name: [
      "iqn.1994-05.com.redhat:529611838e5d"
    ]
    ```

    NVMe Example
    ```
    host_nqn: "nqn.2015-08.com.ibm:nvme:esxi-host04"
    nvme_fc_adapters: [
      "vmhba66"
    ]
    nvme_tcp_adapters: [
      "vmhba68"
    ]
    ```

- rescan_multipath_devices.yml
  - Currently supports Linux, Windows and AIX.
  - For new OS types, provide:
    - Rescan CLI path, or
    - The rescan method/commands required for that OS.

- discover_nvme_devices.yml / nvme_tcp_disconnect.yml
  - Currently support **ESXi** only.
  - Each playbook contains an `Other OS tasks` block (`when: ansible_system == "Other OS"`) with a placeholder task.
    Add the OS-specific commands to discover/connect NVMe subsystems (or to disconnect source NVMe-TCP controllers) there, using the ESXi block as a reference.

- verify_multipath_devices.yml
  - Currently supports Linux (iSCSI/FC multipath), ESXi (NVMe-FC / NVMe-TCP) and AIX.
  - For a new OS, ensure the script produces (or can convert to) output in the following format:

    ```
    {
      "data": [
        {
          "active_paths_on_tgt": {
            "dm-0": {
              "node1": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "node2": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "uuid": "(36005076810da8186b80000000000006e)"
            },
            "dm-1": {
              "node1": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "node2": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "uuid": "(36005076810da8186b80000000000006f)"
            },
            "inventory_name": "linux1"
          },
          "non_compliant_devices": []
        }
      ]
    }
    ```
    The verification logic expects this structure when evaluating compliance with min_active_path.

  - For NVMe-FC / NVMe-TCP the devices are keyed by the namespace **EUI** (from `esxcli nvme namespace list`) per target node, `active_no_paths` counts paths whose controller is online and `inactive_no_paths` counts paths whose controller is offline:

    ```
    {
      "data": [
        {
          "active_paths_on_tgt": {
            "eui.d00000000000000700507608129a81ac": {
              "node1": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "node2": {
                "active_no_paths": 1,
                "inactive_no_paths": 0
              }
            },
            "eui.d00000000000000800507608129a81ac": {
              "node1": {
                "active_no_paths": 2,
                "inactive_no_paths": 0
              },
              "node2": {
                "active_no_paths": 1,
                "inactive_no_paths": 0
              }
            },
            "inventory_name": "esxi1"
          },
          "non_compliant_devices": [
            "Device: eui.d00000000000000700507608129b81bc to target node2 (WWPNs: 50050768121936bc) has 1 paths, minimum required is 2",
            "Device: eui.d00000000000000800507608129d81ad to target node2 (WWPNs: 50050768121936bc) has 1 paths, minimum required is 2"
          ]
        }
      ]
    }
    ```
    For NVMe-TCP, the `non_compliant_devices` messages list the target node's `IPs` instead of `WWPNs`.

## Authors

- Prateek Mandge (prateekmandge@ibm.com)
- Riya Loya (riya.loya27@ibm.com)
- Mohit Chitlange (mochitla@in.ibm.com)
- Ashwin Joshi (ashjosh1@in.ibm.com)
- Chetan Borkar (chetan.borkar@ibm.com)
- Sumit Kumar Gupta (sumit.gupta16@ibm.com)
- Aditya Bhosale (adityabhosale@ibm.com)
- Dhanashri Sonawane (dhanashri.sonawane2@ibm.com)