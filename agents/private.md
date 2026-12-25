# Machines

You can use all three machines. Reach another one through T3 Code: `t3_environment_links` lists what is linked from here, and a machine that isn't linked here may be reachable through one that is.

| Machine | Also called | Hardware | Use it for |
| --- | --- | --- | --- |
| `MacBook Pro` | the Mac, MacBook | M3 Max, 30 GPU cores, 36 GB | macOS builds, Unreal, GPU work. It sleeps and may run on battery. |
| `zufall-desktop` | the desktop, Linux desktop | Ryzen 7 5700X, 31 GB, RTX 2080 with 8 GB | Linux builds, Unreal, GPU work. It may be off. |
| `vmd126589` | `dragon-server`, the server, VPS | 6 cores, 15 GB, no GPU | Anything without a GPU, dev servers, long jobs. It is always on. |

- Blender 5.2 LTS: all three have a `blender` command. On the server, 4.2.3 also stays in `/opt/blender-4.2.3-linux-x64` because crtgrph's model builds use that path.
- Unreal Engine 5.9: `/Users/Shared/Epic Games/UE_5.9` on the Mac, `~/Games/UE_5.9` on the desktop.
- Pillow is installed for `python3` on all three.
- If a task needs a GPU and this machine has none, use the Mac or the desktop without asking. If neither answers, say so and do the rest.
- "This machine" means the one this thread runs on. When I name another one, install, open or test things there.
