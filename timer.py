"""
File: timer.py
Description:
    A CLI timer controlled by an MCMC sampler.
"""

import math
import re
import sys
from time import monotonic, sleep

from mcmc import MetropolisHastings


class Timer:
    '''
    Coordinate a sampler, timer progress, and command-line output.
    Keep real elapsed time separate from simulated timer progress.

    Attributes
    ----------
    sampler : Sampler
        chain whose current position will determine timer speed
    duration : float
        positive, finite countdown length in simulated seconds
    elapsed : float
        simulated seconds accumulated, capped at the countdown duration
    remaining : float
        simulated seconds left, never negative
    '''

    def __init__(self, sampler, duration):
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError('Duration must be positive and finite')
        self.sampler = sampler
        self.duration = duration
        self.elapsed = 0.0

    @property
    def remaining(self):
        '''Return the simulated seconds left in the countdown.'''
        return self.duration - self.elapsed

    def speed(self):
        '''
        Map the current sampler state to a positive timer speed.
        Moving left should reduce speed; moving right should increase it.

        Returns
        -------
        float : simulated seconds per real second; 1.0 means normal speed
        '''
        return 2 ** math.tanh(self.sampler.state)

    def advance(self, seconds):
        '''
        Advance simulated time using a real elapsed interval and current speed.
        This method should not sleep or take a sampler step.

        Parameters
        ----------
        seconds : float
            nonnegative real seconds since the previous timer update
        '''
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError('Elapsed interval must be nonnegative and finite')
        self.elapsed = min(self.duration, self.elapsed + seconds * self.speed())

    def render(self):
        '''
        Build a text view without advancing the sampler or timer.

        Returns
        -------
        str : current sampler position, speed, and remaining minutes:seconds
        '''
        minutes, seconds = divmod(round(self.remaining, 2), 60)
        return (f'SAMPLER\n  state = {self.sampler.state}\n'
                f'TIMER\n  speed = {self.speed():.2f}x\n'
                f'  remaining = {minutes:02.0f}:{seconds:05.2f}')


def display(timer, message=None):
    '''
    Redraw the timer in a terminal, or append plain text when redirected.

    Parameters
    ----------
    timer : Timer
        timer whose current state will be displayed without mutation
    message : str or None
        optional countdown status to display
    '''
    if sys.stdin.isatty() and sys.stdout.isatty():
        print('\033[2J\033[H', end='')  # Clear screen and move cursor to top left.
    print('Probably on time — countdown. Ctrl+C to stop.')
    print(timer.render())
    if message is not None:
        print(message)
    sys.stdout.flush()


def finish_summary(expected, elapsed):
    '''Compare active real seconds with the requested countdown duration.'''
    difference = abs(elapsed - expected)
    if round(difference, 1) == 0:
        return 'Finished on time.'
    amount = f'{difference / 60:.1f} min' if difference >= 60 else f'{difference:.1f}s'
    direction = 'faster' if elapsed < expected else 'slower'
    return f'Finished {amount} ({difference / expected:.1%}) {direction} than expected.'


def parse_duration(value):
    '''Parse positive mm:ss or hh:mm:ss, shared by the CLI and desktop app.'''
    value = value.strip()
    if not re.fullmatch(r'[0-9]+:[0-5][0-9](?::[0-5][0-9])?', value):
        raise ValueError('Use mm:ss or hh:mm:ss')
    duration = 0
    for part in value.split(':'):
        duration = duration * 60 + int(part)
    duration = float(duration)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Duration must be positive and finite')
    return duration


def prompt_duration():
    '''
    Ask for a positive duration as mm:ss or hh:mm:ss, retrying invalid input.

    Returns
    -------
    float : countdown length in simulated seconds
    '''
    while True:
        try:
            return parse_duration(input('Timer length (mm:ss or hh:mm:ss): '))
        except (ValueError, OverflowError):
            print('Enter a positive time as mm:ss or hh:mm:ss (for example, 02:30 or 01:15:00).')


def main():
    '''Ask for a duration, then count down at 10 Hz with sampling at 1 Hz.'''
    try:
        duration = prompt_duration()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    timer = Timer(MetropolisHastings(), duration)
    display(timer)
    previous = monotonic()
    next_step = previous + 1.0
    try:
        while timer.remaining > 0:
            sleep(0.1)
            now = monotonic()
            # shortcut: delayed updates keep the old speed; replay steps if exact cadence is needed.
            timer.advance(now - previous)
            previous = now
            if timer.remaining == 0:
                display(timer, 'Time is up!')
                break
            if now >= next_step:
                timer.sampler.step()
                next_step = now + 1.0
            display(timer)
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
