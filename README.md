# MARS Lab Website

Static site for the Marine and Aerial Robotic Systems (MARS) Lab. Plain HTML/CSS — no build step, no dependencies.

## Structure

```
index.html            Home
people.html           People (director + students + alumni)
projects.html         Projects
publications.html     Publications by year
people/niaz-ahmed.html  Detailed profile page (duplicate per member if desired)
assets/css/style.css  All styling (edit :root colors to re-theme)
assets/img/           Put photos here (e.g. niaz.jpg)
```

Everything you need to edit is marked with `<!-- EDIT -->` comments and `[bracketed placeholders]`.

## Deploy free on GitHub Pages (recommended: lab organization)

1. **Create a GitHub organization** for the lab (Profile menu → Settings → Organizations → New organization → Free plan). Pick a name, e.g. `mars-robotics-lab`.
2. In the org, **create a repository named exactly** `<org-name>.github.io`, e.g. `mars-robotics-lab.github.io`. Make it **Public**.
3. Upload these files (drag-and-drop on the repo page, or):
   ```bash
   cd WebPage
   git init
   git add .
   git commit -m "MARS Lab website"
   git branch -M main
   git remote add origin https://github.com/<org-name>/<org-name>.github.io.git
   git push -u origin main
   ```
4. Repo → **Settings → Pages** → Source: *Deploy from a branch* → Branch: `main`, folder `/ (root)` → Save.
5. Site goes live in ~2 minutes at `https://<org-name>.github.io`.

### Alternative: under your personal account
Create a repo named `marslab` under `niazahmed`, push, enable Pages → live at `https://niazahmed.github.io/marslab`. (Keeps `niazahmed.github.io` free for a future personal site.)

### Custom domain (optional, later)
Buy a domain (~$10/yr), add it in Settings → Pages → Custom domain, and set the DNS records GitHub shows you. Free HTTPS included.

## Routine edits

- **Add a student:** copy a `person-card` block in `people.html`, edit name/role/links.
- **Add a paper:** copy a `pub` block in `publications.html` under the right year.
- **Add a project:** copy a `card` block in `projects.html`.
- **Photos:** put images in `assets/img/`, replace `<div class="avatar">XX</div>` with `<div class="avatar"><img src="assets/img/name.jpg" alt="Name"></div>`.
- **Colors/branding:** edit the `:root` variables at the top of `assets/css/style.css`.

Preview locally by double-clicking `index.html` — no server needed.
