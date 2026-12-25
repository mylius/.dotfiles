# Machines

You can use all three machines. Reach another one through T3 Code: `t3_environment_links` lists what is linked from here, and a machine that isn't linked here may be reachable through one that is.

| Machine | Also called | Hardware | Use it for |
| --- | --- | --- | --- |
| `MacBook Pro` | the Mac, MacBook | M3 Max, 30 GPU cores, 36 GB | macOS builds, Unreal, GPU work. It sleeps and may run on battery. |
| `zufall-desktop` | the desktop, Linux desktop | Ryzen 7 5700X, 31 GB, RTX 2080 with 8 GB | Linux builds, Unreal, GPU work. It may be off. |
| `vmd126589` | `dragon-server`, the server, VPS | 6 cores, 15 GB, no GPU | Anything without a GPU, dev servers, long jobs. It is always on. |

- Blender: all three have a `blender` command. It is 5.2 on the Mac and the desktop but 4.2 on the server, so check that a `.blend` file saved by 5.2 opens on the server before relying on it there.
- Unreal Engine 5.9: `/Users/Shared/Epic Games/UE_5.9` on the Mac, `~/Games/UE_5.9` on the desktop.
- Pillow is installed for `python3` on all three.
- If a task needs a GPU and this machine has none, use the Mac or the desktop without asking. If neither answers, say so and do the rest.
- "This machine" means the one this thread runs on. When I name another one, install, open or test things there.
