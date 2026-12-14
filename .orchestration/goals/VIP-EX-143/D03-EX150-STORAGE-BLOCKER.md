# VIP-EX-150 — D03 storage prerequisite

**Current status:** `HISTORICAL_BLOCKER_SUPERSEDED`; Owner action `OA-VIP-D03-STORAGE-001` was withdrawn by EX-152. EX-173/174 accepted D03 closed with limitations under the later native route. No VM or storage work is required for that accepted scope. The following storage analysis and route conditions are retained as historical EX-150 evidence.

**Disposition:** `BLOCKED_RESOURCE_PREREQUISITE`.

Freshly reconciled host observation: Parallels 26.4.0 (57513) is installed; no registered VM was observed. Host is Apple Silicon/macOS 27.0 with 24 GiB RAM and 54 GiB free at observation. Official Parallels Apple Silicon macOS provisioning guidance documents a default 64 GB virtual disk and supports custom-sized plain disks. Configuration guidance states that a plain disk consumes its configured capacity. The 64 GB default is approximately 59.6 GiB, producing a 5.6 GiB shortfall against observed free space before the restore image, provisioning artifacts, guest OS/application/runtime, or host safety reserve. A separate documented 60 GB default also exceeds 54 GiB.

References: [Parallels Apple Silicon macOS installation](https://kb.parallels.com/en/125561), [Parallels macOS VM configuration and plain disk allocation](https://kb.parallels.com/eu/128842/), [Parallels network modes](https://kb.parallels.com/en/4948), [Parallels VM isolation](https://kb.parallels.com/en/112942).

The default internal-storage route is rejected. A custom smaller disk may be supported but a safe minimum storage requirement has not been established; no explicitly authorized external storage location is evidenced. Do not discover unrelated volumes or delete files. Do not create a VM, download an OS, change security or permissions, or launch the app/guest.

**Owner action:** `OA-VIP-D03-STORAGE-001` — identify an explicitly permitted external storage location for the isolated qualification VM, or make sufficient internal storage available. After a location and disk configuration are selected, compute the required capacity from the full plain-disk allocation, restore image, provisioning artifacts, guest OS/app/runtime and a host reserve. Confirm the installed Parallels version supports the selected host/guest macOS combination before any separately authorized provisioning.

The later qualification route still requires a signed exact candidate/runtime profile, synthetic fixture digest, host/guest containment policy before first boot, PID/bundle/signature/start identity for in-guest `AXUIElementCreateApplication`, positive and wrong-PID/absent controls, existing permissions, resource ceilings, abort/retirement steps and evidence handling. No R185/R186 or D02 probe was rerun. No VM, app, fixture, model or media workload was started.
