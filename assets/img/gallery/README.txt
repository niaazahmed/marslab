MARS LAB — GALLERY PHOTOS
=========================

Drop your photos into THIS folder.

Recommended:
  - Format : .jpg (or .png)
  - Size   : around 1600 px on the long edge
  - Naming : lowercase, no spaces  e.g.  rov-pool-test.jpg

After adding a photo, open gallery.html and add ONE line to the
PHOTOS list near the top of the <script> section:

  { src: "assets/img/gallery/rov-pool-test.jpg", cat: "Field Tests", cap: "ROV pool trial, 2026" },

  src  = path to the file
  cat  = category (a filter button is created automatically)
  cap  = caption shown on hover and in the lightbox
  size = optional, "wide" for a 2-column tile or "tall" for portrait

Suggested categories: Vehicles, Field Tests, Lab, Team, Events

Or just tell Claude the filenames and captions and it will wire them up.
