PROJECT PHOTOS — upload here
============================

One or two photos per project: the prototype, the test setup, the team
at work. These appear as the banner image on each project card.

Naming should match the project, lowercase with hyphens:
  rov-fyp.jpg
  swarm-drone.jpg
  emg-wheelchair.jpg
  eeg-bci.jpg

Recommended: landscape orientation, ~1200 px wide.

Then in projects.html, replace that card's placeholder block:

    <div class="proj-thumb empty">
      <svg ...> ... </svg>
    </div>
with
    <div class="proj-thumb">
      <img src="assets/img/projects/rov-fyp.jpg" alt="Underwater ROV">
    </div>

Or just upload them and tell Claude which project each belongs to.
