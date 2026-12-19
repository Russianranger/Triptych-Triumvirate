# TRASC Android and LAN adaptations

For the [December reliability changes](RELIABILITY.md), deploy the matching
ARM64 binaries, quests, Lua modules and plugins together. The host must
regenerate shared memory after the database updates. Use a separate test
profile when validating a new bundle.

### Local customizations in this fork

Synced with `saltamontes5k/Triptych-Triumvirate` through
`bdf5c71675e8f73d3a2a8d64052825b52269ba28` (December 3 integration), retaining the
Android/LAN adaptations below. Source merge checks and their scope are recorded in
[UPSTREAM_SYNC.md](UPSTREAM_SYNC.md).

The source restores the local/LAN changes saved on `pre-sync`: the periodic client-version
warning and forced Bazaar transfer are disabled, as are the UCS Discord webhook queue calls
and processing thread. `Custom:ServerAuthStats` remains available for multiclass client
updates. These source changes require rebuilding and deploying **zone** and **ucs**; the
existing pre-built binaries do not include this restoration. See
[Post-install fixes](#post-install-fixes) for details.

---

### Android ARM64 (Debian/Ubuntu proot through Termux)

On Android devices such as the AYN Thor, run these commands inside the Debian/Ubuntu
ARM64 proot environment used for the server. Install the Linux dependencies above in
that environment first. The Lua paths below refer to the proot distribution's libraries.

From the repository root, enter the server source directory and configure the build:

```bash
cd Release-NMS-Server
cmake -S . -B build \
  -DLUA_INCLUDE_DIR=/usr/include/lua5.1 \
  -DLUA_LIBRARY=/usr/lib/aarch64-linux-gnu/liblua5.1.so
```

`zone/CMakeLists.txt` includes
`target_include_directories(lua_zone PRIVATE ${LUA_INCLUDE_DIR})` immediately after
the `lua_zone` library declaration so its sources can find Lua headers such as `lua.hpp`.

Build from the same server source directory:

```bash
cmake --build build -j2
```

---


## Post-install fixes

### Client-version enforcement

`Release-NMS-Server/zone/client_process.cpp` retains the `pre-sync` customization that
comments out the `RuleB(Custom, ServerAuthStats) && InZone() && !CAuthorized` block. This
prevents its repeated client-version warnings and forced transfer to the Bazaar. It does
not disable account login or change the `Custom:ServerAuthStats` rule, which other
multiclass features use. A compatible client add-on is still needed for the features that
depend on it.

### Discord webhooks in UCS

Discord forwarding is disabled in this fork's source to avoid repeated `404 Unknown Webhook`
errors on installations without a valid webhook:

- `ucs/worldserver.cpp`: the `QueuePlayerEventMessage` and `QueueWebhookMessage` calls are
  commented out.
- `ucs/ucs.cpp`: `std::thread(PlayerEventQueueListener).detach()` is commented out.

The listener function remains in place. To restore Discord forwarding, configure valid
webhooks and uncomment **both queue calls and the thread creation**, then rebuild UCS.
Ordinary chat/mail processing and player-event log initialization remain enabled. Do not
remove unrelated game content named Discord, such as Priest of Discord or Gates of Discord.

For an existing Linux build configured in `Release-NMS-Server/build`, run from the repository
root:

```bash
cmake --build Release-NMS-Server/build --target zone ucs -j2
```

Adjust the build-directory path to match your existing CMake build. Stop the server, deploy
the rebuilt `zone` and `ucs` binaries to the runtime installation if it is separate, then
restart. Pulling source alone does not update running binaries.

### Perl DBD::mysql door/quest errors

If clicking doors or running quests reports `Can't locate DBD/mysql.pm` or
`install_driver(mysql) failed`, install the module in the environment that actually runs
the server. On Debian/Ubuntu, including a Debian/Ubuntu proot installation:

```bash
sudo apt update
sudo apt install -y libdbd-mysql-perl
perl -MDBD::mysql -e 'print "DBD::mysql loaded OK\n"'
```

Omit `sudo` when already running as root. These are Debian/Ubuntu package names; installing
the module in another host environment does not make it available inside proot. Restart the
affected zone/server after installing it. No C++ source change is required.

### Nektulos Forest NPC elevation and pathing

On the installation tested with the older Triune seed, NPCs falling from above, walking
underground, or following paths through the air were resolved by using the legacy Nektulos
geometry/navigation files. Apply this only when the symptoms and map mismatch are present;
the current database may use different geometry. Map packs are supplied separately.

Stop the server and, from its runtime directory, first confirm that both legacy files
exist. Back up and replace only the `.map` and `.nav` files:

```bash
(
    set -eu
    test -f maps/legacy/base/nektulos.map
    test -f maps/legacy/nav/nektulos.nav
    nektulos_backup_dir=$(mktemp -d maps/nektulos-backup.XXXXXX)
    cp -a maps/base/nektulos.map "$nektulos_backup_dir/"
    cp -a maps/nav/nektulos.nav "$nektulos_backup_dir/"
    printf 'Nektulos backup: %s\n' "$nektulos_backup_dir"
    cp -f maps/legacy/base/nektulos.map maps/base/nektulos.map
    cp -f maps/legacy/nav/nektulos.nav maps/nav/nektulos.nav
    ls -lh maps/base/nektulos.map maps/nav/nektulos.nav
)
```

Keep the printed backup path. Water files are unchanged. Restart the server so the zone
process loads the replacement files; leaving and re-entering a still-running zone is not
enough. Check NPC spawn elevations and roaming paths in Nektulos. Do not mass-edit database
spawn elevations to compensate for incorrect map geometry.

To undo the replacement, stop the server and use the actual backup path printed above:

```bash
cp -f maps/nektulos-backup.XXXXXX/nektulos.map maps/base/nektulos.map
cp -f maps/nektulos-backup.XXXXXX/nektulos.nav maps/nav/nektulos.nav
```

Restart the server again after restoring the files.

---

