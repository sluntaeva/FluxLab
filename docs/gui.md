# First desktop interface

Run `.\.venv\Scripts\python.exe gui.py` from the repository root.
PySide6 provides the window and Matplotlib the embedded plots and toolbar.
The existing main.py and module demonstrations remain unchanged.

Select steady 1D conduction, steady 2D diffusion or transient Stokes channel
flow. Change the labeled parameters, press Calculate, inspect the graph and
save a PNG. Forms, status messages and plot labels use English.
The channel note distinguishes transient results from the steady reference.

All numerical work calls existing solvers through GUI-independent adapters
in src/gui/calculations.py. A single background worker keeps the event loop
responsive. Qt and plotting operations stay on the main thread. Stop requests
are checked between channel time steps. A direct diffusion solve finishes
before cancellation can be acknowledged. Closing the window requests stop.
The initial GUI bounds input sizes and limits channel runs to 20000 steps;
these are interactive limits, not limits of the numerical core.

Errors appear in the status area without closing the application. Export is
available only after successful computation; the Matplotlib toolbar supplies
zoom, pan and navigation. This version does not include geometry editing,
project persistence, meshing arbitrary shapes or wall-bounded nonlinear flow.
