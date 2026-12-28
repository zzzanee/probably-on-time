"""
File: mcmc.py
Description:
    Markov chain Monte Carlo (MCMC) sampling objects.
"""

import math
import random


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
    Sample a standard normal target using a symmetric Gaussian random walk.
    The proposal symmetry cancels the Hastings proposal-density ratio.

    Parameters
    ----------
    state : float
        finite initial position, default 0.0
    proposal_scale : float
        positive, finite standard deviation of the proposal, default 1.0
    rng : random.Random or None
        random source; pass a seeded Random for reproducible samples
    '''

    def __init__(self, state=0.0, proposal_scale=1.0, rng=None):
        super().__init__(state)
        if not math.isfinite(proposal_scale) or proposal_scale <= 0:
            raise ValueError('Proposal scale must be positive and finite')
        self.proposal_scale = proposal_scale
        self.rng = rng if rng is not None else random.Random()

    def step(self):
        '''
        Accept a proposal with probability min(1, target(new) / target(old)).
        Rejections still count as steps and return the unchanged position.

        Returns
        -------
        float : chain position after accepting or rejecting a proposal
        '''
        proposal = self.rng.gauss(self.state, self.proposal_scale)
        if math.isfinite(proposal):
            # Factor the difference of squares to avoid overflowing both squares.
            current, candidate = abs(self.state), abs(proposal)
            log_ratio = (current - candidate) * (current / 2 + candidate / 2)
            if log_ratio >= 0 or self.rng.random() < math.exp(log_ratio):
                self.state = proposal
        return self.state
