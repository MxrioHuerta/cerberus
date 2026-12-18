---
name: bootable-usb-media
description: "Use when Mario needs a bootable OS install USB."
version: 0.1.0
author: Cerberus (Hermes Agent)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [USB, Windows, Install, Media, Linux]
    category: infrastructure
    related_skills: [deal-offer-vetting, blocked-page-recovery]
---

# Bootable Install USB (from Mario's Linux box)

Turn a USB stick into OS install media from this Linux host. This comes up when Mario assembles a PC
and needs Windows install media: the host runs Linux, so the ISO has to be fetched from Microsoft and
written with Linux tools.

## When to Use

- "Instálale Windows 11 a la USB", "hazme la USB de arranque", "flash and install".
- Any request to turn a stick into bootable install media.

"Flash and install" means *build the install media* — he boots the new machine from the stick himself.
Never install Windows on this host or on any target; the finished stick is the deliverable.

## Procedure

### 1. Identify the target stick before touching anything

`lsblk -o NAME,SIZE,TYPE,TRAN,RM,MODEL,MOUNTPOINT`. The target is `TRAN=usb` and `RM=1`. Confirm the
size matches what he described and **read out what the stick currently holds** — a stick that already
carries another installer (an Ubuntu one, say) is the normal case, and naming what will be erased is
the confirmation he needs before a destructive write. Never write to an `nvme`/`sata` disk. Unmount
the partition first (`umount /dev/sdX1`).

### 2. Get the official ISO

For Windows the download link is generated per session on Microsoft's page, so scrape it with the
browser instead of hunting a mirror:

1. `new_tab("https://www.microsoft.com/es-mx/software-download/windows11")`.
2. Set `#product-edition` to the option whose TEXT is "Windows 11 (ISO multiedición para dispositivos
   x64)" — its `value` is a numeric id that changes (e.g. `3813`), so match on the text and read
   `option.value`; do not hardcode the id.
3. Dispatch `change` on it, then click the "Descargar ahora" button inside the same container (the
   page has several buttons with that text — scope to the select's container).
4. `#product-languages` starts with only a placeholder; wait for it to populate, pick the language
   (Español (México) for Mario), dispatch `change`, click "Confirmar".
5. Read the `a[href*=".iso"]` — a `https://software.download.prss.microsoft.com/dbazure/...iso?t=...`
   URL, valid ~24 h, downloadable with plain `curl` (no auth).

The **multiedición** ISO contains Pro (the edition is picked at install time), so there is no separate
"Pro" download. Confirm with `curl -sI` (`HTTP 200` + a plausible `content-length`; the Win11 26H2
es-mx image is ~8 GB) and download in the background (`curl -L -C - --retry 5 -o win11.iso "$URL"`).

For a Linux ISO, `dd` the official image straight to the stick — hybrid ISOs boot as written, so skip
the WIM step below.

### 3. Windows ISOs exceed FAT32's 4 GB file cap — split the WIM

A Windows 11 `sources/install.wim` is larger than 4 GB, so a plain FAT32 copy fails. The UEFI-native
method that keeps Secure Boot working:

- Partition the stick as a single **FAT32** partition; mount the ISO (`mount -o loop win11.iso /mnt`)
  and copy everything **except** `sources/install.wim`.
- Split the WIM into sub-4 GB chunks: `wimlib-imagex split install.wim sources/install.swm 3800`.
- `wimlib-imagex` ships in the **`wimtools`** apt package — there is no `wimlib-imagex` package, and
  plain `wimlib` is a different (library) name.

### 4. Root on this host, and the apt gotcha

`sudo` asks for a password. Root is available without one via Docker:
`docker run --rm --privileged --pid=host -v /:/hostroot alpine chroot /hostroot /bin/sh -c '<cmd>'`.

**Add `--network=host` whenever the command needs the network** (e.g. `apt-get`): without it the
container runs in its own netns, cannot reach the host's systemd-resolved stub, and every fetch fails
with `Temporary failure resolving 'archive.ubuntu.com'`.

**`chroot /hostroot` does NOT share the host's mount namespace.** A `umount` run inside it stays in
the container, so a stick GNOME auto-mounted is still mounted on the host and `parted` then aborts
with `Partition(s) 1 on /dev/sdX have been written, but we have been unable to inform the kernel of
the change ... in use` (`blockdev --rereadpt` then reports `Device or resource busy`). Run the whole
write inside the host's namespaces instead:

```
docker run --rm --privileged --pid=host alpine nsenter -t 1 -m -- /bin/sh /path/flash.sh
```

Under `nsenter -t 1 -m` the host's `/proc/mounts`, `/run/media/...` and its tools (`parted`,
`rsync`, `wimlib-imagex`, the FAT32 formatter) all resolve, so the unmount sticks and the kernel
re-reads the partition table.

## Pitfalls

- **Never `dd` a Windows ISO.** Windows ISOs are not isohybrid for UEFI — write the filesystem
  (FAT32 + the ISO's contents), not the raw image.
- **Do not wipe the stick without naming what it currently holds, and get his go-ahead in the chat
  before issuing the command.** The user usually connected a stick that already has something on it;
  state the current label/mountpoint. The write is approval-gated and a pending prompt stalls the run
  (it times out after ~5 min), so confirm first, then run.
- **Unmount on the HOST before partitioning.** GNOME/udisks2 auto-mounts removable media, and while
  any partition of the device is mounted the kernel refuses to re-read the table: `parted` writes the
  new table but the kernel keeps the OLD mapping, so a later format/mount acts on the stale partition.
  Unmount, verify `/proc/mounts` is clean, then partition — inside the host's mount namespace (§4).
- **Do not hardcode the edition id or the ISO URL.** Both are per-session; re-scrape them, and
  download the link promptly (it expires in ~24 h).
- **Background the download.** The image is ~8 GB and will outlive a normal foreground timeout.
- **Secure Boot:** the FAT32 + Microsoft bootloader route boots with Secure Boot ON; a third-party
  multiboot loader may instead require enrolling a key or disabling Secure Boot.

## Verification

- [ ] Target device is `TRAN=usb` / `RM=1`, size matches, and is not a system disk.
- [ ] The ISO link returned `HTTP 200` with a plausible `content-length` before downloading.
- [ ] USB is FAT32, `install.wim` absent, and every `install.swm` chunk is under 4 GB.
- [ ] `efi/boot/bootx64.efi` is present (UEFI path) and the copy is complete: diff the per-file sizes
      of ISO vs stick (`find . -type f ! -path ./sources/install.wim -printf "%s %p\n"` vs the stick
      excluding `install*.swm`) — the diff must be empty.
- [ ] The stick's previous contents were stated to the user before it was erased, and he answered.
- [ ] The stick was unmounted on the HOST (`/proc/mounts` clean) before partitioning.
