# Import folder for a rebuild

Use this folder only when this project should be **rebuilt from another sdd-amber project**. Otherwise ignore it.

1. In the **old** project run `/sdd-amber:rebuild-export`. It creates the folder `.amber/rebuild/export/` there.
2. Copy the **content** of that folder into this folder, `.amber/rebuild/import/`. You need nothing else from the old project.
3. In **this** project run `/sdd-amber:rebuild-import`. It shows what it found and asks what should change.
4. Optional: put more material here (notes, screenshots, interface descriptions). The rebuild reads it.
5. Run `/sdd-amber:rebuild`.

New or changed behavior does not belong here. Write it into `.amber/inbox/requests.md` and run `/sdd-amber:resolve`.
