# Earlier host launcher

The [launcher.1 directory](launcher.1/) holds the ten reviewed files for the earlier launcher. Apply the two matching host script templates from the existing dist.1 commit before copying the launcher.1 files.

Run from the repository root in Bash. Use a new destination directory.

```bash
dest=../incfinder-launcher.1
git worktree add --detach "$dest" 2c459af6795eac200a4ccbf45b9537bd2ff792bd
git -C "$dest" restore --source=71ff680bdce589598c1d2ba401efc0d4ec0197f2 --worktree -- launcher/start.cmd.in launcher/start.sh.in
git archive --format=tar HEAD:candidates/launcher.1 | tar -xf - -C "$dest"
```
