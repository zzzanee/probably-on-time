# Probably on time

A command-line countdown that randomly speeds up and slows down using
Metropolis–Hastings sampling. Pure Python, no dependencies.

## Run it

```sh
python3 timer.py
```

Enter a duration as `mm:ss` (such as `02:30`) or `hh:mm:ss` (such as `01:15:00`).
Seconds must be 00–59, as must minutes in the `hh:mm:ss` format. Decimal minutes
are not accepted. The timer will count down to zero.

## How it works

- The sampler takes a random-walk step using the Metropolis Hastings algorithm
  approximately once per second across standard normal distribution.
- Its position controls the timer speed with left slowing the timer down and right
  speeding it up.
- Speed stays between 0.5x and 2x, with 1x at position zero.
- The display refreshes approximately 10 times per second.

Finish times are not exact, though should be fairly close to the original time set
given enough time to do so.

## Files

- `mcmc.py` — sampler interface and Metropolis–Hastings implementation.
- `timer.py` — countdown, duration prompt, and terminal display.

Other MCMC algorithms may be implemented as well as a possible mini GUI application