"""Small desktop countdown with an animated MCMC walk. Run: python3 app.py."""

import math
from time import monotonic
import tkinter as tk
from tkinter import font, ttk

from mcmc import ALGORITHMS, DISTRIBUTIONS, normal
from timer import Timer, finish_summary, parse_duration


class App:
    def __init__(self, root):
        self.root = root
        root.title('Probably on time')
        root.geometry('820x600')
        controls = ttk.Frame(root, padding=12)
        controls.pack(fill='x')
        options = ttk.Frame(controls)
        options.pack(side='left')
        self.duration = tk.StringVar(value='02:30')
        self.algorithm = tk.StringVar(value=next(iter(ALGORITHMS)))
        self.distribution = tk.StringVar(value='Normal')
        self.stddev = tk.StringVar(value='1.0')
        ttk.Label(options, text='Duration').pack(side='left')
        duration = ttk.Entry(options, textvariable=self.duration, width=12)
        duration.pack(side='left', padx=12)
        self.settings = [duration]
        self.button = ttk.Button(options, text='Start', command=self.toggle)
        self.button.pack(side='left', anchor='s')
        self.reset_button = ttk.Button(options, text='Reset', command=self.reset)
        self.reset_button.pack(side='left', anchor='s')
        self.view_button = ttk.Button(controls, text='Timer only', command=self.toggle_view)
        self.view_button.pack(side='right')
        self.readout = tk.StringVar()
        self.timer_font = font.nametofont('TkFixedFont').copy()
        self.timer_font.configure(size=72)
        self.timer_label = ttk.Label(root, textvariable=self.readout, font=self.timer_font,
                                     width=9, anchor='center', padding=(12, 8))
        self.timer_label.pack(expand=True)
        self.details = tk.StringVar()
        details_label = ttk.Label(root, textvariable=self.details, anchor='center')
        details_label.pack(fill='x')
        bottom = ttk.Frame(root, padding=12)
        bottom.pack(fill='x')
        bottom.columnconfigure(1, weight=1)
        settings = ttk.Frame(bottom)
        settings.grid(row=0, column=0, sticky='nw')
        for label, variable, choices in (
            ('Algorithm', self.algorithm, ALGORITHMS),
            ('Distribution', self.distribution, DISTRIBUTIONS),
        ):
            ttk.Label(settings, text=label).pack(anchor='w')
            widget = ttk.Combobox(settings, textvariable=variable,
                                  values=list(choices), state='readonly', width=22)
            widget.bind('<<ComboboxSelected>>', lambda event: self.reset())
            widget.pack(fill='x', pady=(0, 6))
            self.settings.append(widget)
        ttk.Label(settings, text='Normal standard deviation (0.1–10)').pack(anchor='w')
        self.sigma_input = ttk.Spinbox(settings, textvariable=self.stddev,
                                       from_=0.1, to=10, increment=0.1, width=10,
                                       command=self.reset)
        self.sigma_input.pack(fill='x', pady=(0, 6))
        self.sigma_input.bind('<Return>', lambda event: self.reset())
        self.sigma_input.bind('<FocusOut>', lambda event: self.timer is None and self.reset())
        self.settings.append(self.sigma_input)
        self.step_interval = tk.DoubleVar(value=0.5)
        interval_label = ttk.Label(settings, text='Step interval: 0.50s')
        interval_label.pack(anchor='w')
        self.interval_slider = ttk.Scale(settings, from_=0.2, to=2.0,
                                         variable=self.step_interval,
                                         command=lambda value: interval_label.configure(
                                             text=f'Step interval: {float(value):.2f}s'))
        self.interval_slider.pack(fill='x')
        self.canvas = tk.Canvas(bottom, background='white', highlightthickness=0,
                                width=440, height=220)
        self.canvas.grid(row=0, column=1, sticky='nsew', padx=(20, 0))
        self.status = tk.StringVar()
        status_label = ttk.Label(root, textvariable=self.status, padding=(12, 8))
        status_label.pack(anchor='w')
        self.compact = False
        self.panels = [details_label, bottom]
        self.panel_packs = [panel.pack_info() for panel in self.panels]
        root.bind('<Escape>', lambda event: self.compact and self.toggle_view())
        self.timer_label.bind('<Double-Button-1>', lambda event: self.toggle_view())
        self.reset()
        self.tick()

    def toggle_view(self):
        self.compact = not self.compact
        self.view_button.configure(text='Show options' if self.compact else 'Timer only')
        if self.compact:
            for panel in self.panels:
                panel.pack_forget()
        else:
            for panel, options in zip(self.panels, self.panel_packs):
                panel.pack(**options)

    def reset(self):
        try:
            sigma = float(self.stddev.get()) if self.distribution.get() == 'Normal' else 1.0
            if not math.isfinite(sigma) or not 0.1 <= sigma <= 10:
                raise ValueError
        except ValueError:
            self.status.set('Normal standard deviation must be between 0.1 and 10.')
            return False
        self.running = False
        self.timer = None
        self.normal_sigma = sigma
        target = DISTRIBUTIONS[self.distribution.get()]
        if self.distribution.get() == 'Normal' and sigma != 1:
            target = lambda x: normal(x / sigma)
        self.sampler = ALGORITHMS[self.algorithm.get()](target=target)
        self.history = []
        self.pending = None
        self.clock = 0.0
        self.phase_started = 0.0
        self.phase_fraction = 1.0
        self.button.configure(text='Start', state='normal')
        for widget in self.settings:
            widget.configure(state='readonly' if isinstance(widget, ttk.Combobox) else 'normal')
        self.sigma_input.configure(state='normal' if self.distribution.get() == 'Normal'
                                   else 'disabled')
        self.readout.set('00:00.0')
        self.details.set('Ready — enter mm:ss or hh:mm:ss')
        self.status.set('')
        self.draw()
        return True

    def toggle(self):
        if self.running:
            self.update_time()
            self.running = False
            if self.timer.remaining > 0:
                self.button.configure(text='Resume')
            return
        if self.timer is None:
            if not self.reset():
                return
            try:
                self.timer = Timer(self.sampler, parse_duration(self.duration.get()))
            except (ValueError, OverflowError):
                self.status.set('Enter a positive duration: mm:ss or hh:mm:ss.')
                return
            for widget in self.settings:
                widget.configure(state='disabled')
        self.status.set('')
        self.previous = monotonic()
        self.running = True
        self.button.configure(text='Pause')

    def update_time(self):
        now = monotonic()
        interval = now - self.previous
        self.previous = now
        # Count only active time up to completion, not the last frame's overshoot.
        self.clock += min(interval, self.timer.remaining / self.timer.speed())
        self.timer.advance(interval)
        if self.timer.remaining == 0:
            self.running = False
            self.pending = None
            self.button.configure(text='Done', state='disabled')
            self.status.set(finish_summary(self.timer.duration, self.clock))
        elif self.clock - self.phase_started >= self.step_interval.get() * self.phase_fraction:
            # shortcut: delayed UI callbacks take one step, not a catch-up burst.
            self.phase_started = self.clock
            if self.pending is None:
                proposal = self.sampler.propose()
                if math.isfinite(proposal):
                    self.pending = (self.sampler.state, proposal)
                    self.phase_fraction = 0.35
                else:
                    self.status.set('Rejected a non-finite proposal.')
                    self.phase_fraction = 1.0
            else:
                start, proposal = self.pending
                accepted = self.sampler.resolve(proposal)
                self.history.append((start, proposal, accepted, self.clock))
                self.pending = None
                self.phase_fraction = 0.65
        seconds, tenths = divmod(round(self.timer.remaining * 10), 10)
        minutes, seconds = divmod(seconds, 60)
        self.readout.set(f'{minutes:02d}:{seconds:02d}.{tenths}')
        self.details.set(f'{self.timer.speed():.2f}x    x = {self.sampler.state:.2f}')

    def tick(self):
        if self.running:
            self.update_time()
        self.draw()
        self.callback = self.root.after(16, self.tick)

    def draw(self):
        self.history = [step for step in self.history if self.clock - step[3] < 8]
        if self.compact:
            return
        canvas = self.canvas
        canvas.delete('all')
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 100 or height < 100:
            return
        positions = [self.sampler.state]
        for start, end, _, _ in self.history:
            positions.extend((start, end))
        if self.pending:
            positions.extend(self.pending)
        extent = max(4 * self.normal_sigma, math.ceil(max(abs(x) for x in positions)) + 1)
        target = self.sampler.target
        xs = [-extent + 2 * extent * i / 300 for i in range(301)]
        densities = [math.exp(target(x)) for x in xs]
        peak = max(densities)

        def point(x):
            return (40 + (x + extent) / (2 * extent) * (width - 80),
                    height - 32 - math.exp(target(x)) / peak * (height - 60))

        canvas.create_line(40, height - 32, width - 40, height - 32, fill='#999999')
        for x in (-extent, 0, extent):
            px, _ = point(x)
            canvas.create_text(px, height - 15, text=f'{x:g}', fill='#555555')
        curve = [coordinate for x in xs for coordinate in point(x)]
        canvas.create_line(*curve, fill='#777777', width=2,
                           smooth=self.distribution.get() != 'Uniform')

        def dot(x, color):
            px, py = point(x)
            canvas.create_oval(px - 4, py - 4, px + 4, py + 4, fill=color, outline='')

        for start, end, accepted, born in self.history:
            fade = min(1, (self.clock - born) / 8)
            base = (25, 130, 65) if accepted else (200, 45, 45)
            color = '#' + ''.join(f'{round(c + (255 - c) * fade):02x}' for c in base)
            if self.pending is None and born == self.history[-1][3]:
                canvas.create_line(*point(start), *point(end), fill=color, width=2,
                                   arrow='last')
            dot(start, color)
            if accepted:
                dot(end, color)
        if self.pending:
            canvas.create_line(*point(self.pending[0]), *point(self.pending[1]),
                               fill='black', width=2, arrow='last')
        dot(self.sampler.state, '#198241')


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
