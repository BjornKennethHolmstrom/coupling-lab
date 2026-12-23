"""Shared resources: built and maintained by people's free time and by the job guarantee."""
import numpy as np

from . import people as p


def start(w):
    w.commons = np.zeros(w.n_regions)            # what they yield, in months of need per month
    w.commons_growing = np.zeros(w.n_regions)    # built but not yet mature
    w.commons_given = np.zeros(w.n)              # what each person gets from them
    w.shared_work = np.zeros(w.n)
    w.shared_work_avg = np.zeros(w.n)
    w.shared_work_done = 0.0
    w.materials = np.zeros(w.n_regions)
    w.materials_bought = w.materials_used = 0.0


def provide(w):
    """Everyone with access gets an equal part of what the region's commons yield."""
    member = np.ones(w.n, bool)
    if w.s.commons_members_only:
        member = w.shared_work_avg >= 0.02       # contributed during the past year
    members = np.bincount(w.region, member, minlength=w.n_regions).astype(float)
    each = np.divide(w.commons, members, out=np.zeros(w.n_regions), where=members > 0)
    w.commons_given = np.where(member, np.minimum(each, w.s.commons_max)[w.region], 0.0)


def work(w):
    """People give some of their free time, more if they are secure. Upkeep comes first."""
    s = w.s
    free_time = np.where(w.employed, 0.15 + 0.85 * (1 - w.hours * w.auto_hours),
                         np.where(w.in_jg, 1.0 - s.jg_hours,
                                  np.where(w.path == p.SEEKING, 0.3, 1.0)))
    if s.care_needs:                             # care comes first
        free_time = np.maximum(0, free_time - w.care_load)
    given = free_time * w.gives_time * np.where(w.secure(), 1.0, 0.3)
    w.shared_work = (given + w.jg_shared_time) * w.capacity
    w.shared_work_avg = 0.92 * w.shared_work_avg + 0.08 * w.shared_work

    labour = np.bincount(w.region, w.shared_work, minlength=w.n_regions)
    if s.materials > 0:                          # without materials nothing gets done
        labour = np.minimum(labour, w.materials / s.materials)
        w.materials = np.maximum(0.0, w.materials - s.materials * labour)
        w.materials_used += float(s.materials * labour.sum())
    upkeep = s.commons_care * w.commons
    done = np.minimum(labour, upkeep)
    kept = np.divide(done, upkeep, out=np.ones(w.n_regions), where=upkeep > 0)
    w.commons *= 1 - (s.commons_decay + s.commons_neglect * (1 - kept))
    maturing = w.commons_growing / s.commons_mature
    w.commons += maturing
    w.commons_growing += (1.0 / s.commons_build) * (labour - done) - maturing
    w.shared_work_done = labour.sum()
