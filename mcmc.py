"""
File: mcmc.py
Description:
    Markov chain Monte Carlo (MCMC) sampling objects.
"""

import math
import random


def normal(x):
    return -0.5 * x * x


def uniform(x):
    return 0.0 if -2 <= x <= 2 else -math.inf


def bimodal(x):
    left, right = normal((x + 2) / 0.7), normal((x - 2) / 0.7)
    peak = max(left, right)
    if peak == -math.inf:
        return peak
    return peak + math.log((math.exp(left - peak) + math.exp(right - peak)) / 2)


# Unnormalized log densities; all presets have positive density at zero.
DISTRIBUTIONS = {'Normal': normal, 'Uniform': uniform, 'Bimodal': bimodal}


class Sampler:
    '''
    Hold the current position of a one-dimensional Markov chain.
    Implement step() in a subclass to add another MCMC algorithm.

    Attributes
    ----------
    state : float
        current position; farther left means slower timer progress,
        and farther right means faster timer progress
    '''

    def __init__(self, state=0.0):
        if not math.isfinite(state):
            raise ValueError('Initial state must be finite')
        self.state = state

    def step(self):
        '''
        Take one MCMC step and return the resulting state.
        A rejected proposal must leave the current state unchanged.

        Returns
        -------
        float : chain position after accepting or rejecting a proposal
        '''
        raise NotImplementedError('Subclasses must implement step()')


class MetropolisHastings(Sampler):
    '''
    Sample a log-density target using a symmetric Gaussian random walk.
    The proposal symmetry cancels the Hastings proposal-density ratio.

    Parameters
    ----------
    state : float
        finite initial position, default 0.0
    proposal_scale : float
        positive, finite standard deviation of the proposal, default 1.0
    rng : random.Random or None
        random source; pass a seeded Random for reproducible samples
    target : callable
        unnormalized log density, default standard normal
    '''

    def __init__(self, state=0.0, proposal_scale=1.0, rng=None, target=normal):
        super().__init__(state)
        if not math.isfinite(proposal_scale) or proposal_scale <= 0:
            raise ValueError('Proposal scale must be positive and finite')
        self.proposal_scale = proposal_scale
        self.rng = rng if rng is not None else random.Random()
        self.target = target
        if target is not normal and not math.isfinite(target(state)):
            raise ValueError('Initial state must have positive, finite density')

    def propose(self):
        return self.rng.gauss(self.state, self.proposal_scale)

    def _accept(self, log_ratio):
        return log_ratio >= 0 or self.rng.random() < math.exp(log_ratio)

    def resolve(self, proposal):
        '''Accept or reject a proposal, updating state only on acceptance.'''
        if not math.isfinite(proposal):
            return False
        if self.target is normal:
            # Factoring avoids overflowing both squares for large states.
            current, candidate = abs(self.state), abs(proposal)
            log_ratio = (current - candidate) * (current / 2 + candidate / 2)
        else:
            log_ratio = self.target(proposal) - self.target(self.state)
        accepted = self._accept(log_ratio)
        if accepted:
            self.state = proposal
        return accepted

    def step(self):
        '''
        Propose and resolve one step using this sampler's acceptance rule.
        Rejections still count as steps and return the unchanged position.

        Returns
        -------
        float : chain position after accepting or rejecting a proposal
        '''
        self.resolve(self.propose())
        return self.state


class Barker(MetropolisHastings):
    '''Same symmetric walk, with Barker's ratio / (1 + ratio) acceptance rule.'''

    def _accept(self, log_ratio):
        if log_ratio >= 0:
            probability = 1 / (1 + math.exp(-log_ratio))
        else:
            ratio = math.exp(log_ratio)
            probability = ratio / (1 + ratio)
        return self.rng.random() < probability


ALGORITHMS = {'Metropolis–Hastings': MetropolisHastings, 'Barker': Barker}
