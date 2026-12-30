# Probably on time

A countdown that randomly speeds up and slows down using MCMC sampling.
Pure Python; the desktop app uses Tkinter (included with many Python installs).

## Run it

```sh
python3 app.py
```

Enter a duration as `mm:ss` or `hh:mm:ss`, choose an algorithm and distribution,
then Start. The fixed-width countdown shows tenths of a second. Settings sit bottom
left; the walk is bottom right. Pause/Resume freezes both; Reset unlocks settings.
Click **Timer only** to hide the sampler settings and plot without resizing;
**Show options** restores them. Duration, Start/Pause, Reset, and finish messages
stay visible. The countdown and sampler keep running.
On completion, see how much faster/slower it finished in time and percentage
of the requested duration (pauses excluded).
The step-interval slider works live (0.2–2 seconds, default 0.5). If Tkinter is
missing, install your Python's Tk support. The original terminal version still
runs with `python3 timer.py`.

## How it works

- Choose Metropolis–Hastings or Barker sampling, with a Gaussian random walk.
- Targets: normal (standard deviation adjustable from 0.1–10), uniform on [-2, 2],
  or a two-peaked normal mixture. Standard deviation changes the target, not the proposal.
- Each proposal draws a black arrow on the density curve. After 35% of the step
  interval it turns green (accepted, moves the dot) or red (rejected, stays put).
  Arrows disappear with the next proposal; old dots fade over eight running seconds.
- Left slows the timer; right speeds it up.
  Speed stays between 0.5x and 2x, with 1x at zero. Targets aren't recentered or
  adjusted to make finish times fair.

## Files

- `app.py` — desktop controls and animated walk.
- `mcmc.py` — samplers and target log densities.
- `timer.py` — shared countdown logic and terminal interface.
