---
name: Tkinter VNC runtime
description: Python interpreter and display-size constraints for the native desktop app.
---

In this repl, the basic Python builds did not provide `_tkinter`, and adding Tcl/Tk packages alone was insufficient. Installing the full Python build with Tcl/Tk enabled made native Tk windows work. The VNC display is 800×600, so the app must size itself to the screen and use a compact layout.

**Why:** Tk startup failed with missing `_tkinter`, and the original 1400×880 window exceeded the available VNC display.

**How to apply:** Before verifying Tk changes, confirm `python3` can import `tkinter`; smoke-test the real widgets in the VNC display and keep the compact layout usable at 800×600.