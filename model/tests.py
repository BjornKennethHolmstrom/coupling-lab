"""Automatic tests, also for the newer parts of the model. Run them after every change:

    python3 tests.py             about two minutes
    python3 tests.py --accept    keep today's numbers as the right ones

check.py compares the model with v0.6.2. Here societies from later versions live for some decades,
and end up where they did when the test was written. If you change how the world works on purpose
some of them will fail, as they should. Look at what changed, write it down in DESIGN_LOG.md, and
then use --accept. GitHub runs both files whenever something is pushed.
"""
import copy
import json
import os
import sys
import tempfile
import unittest

import numpy as np

import check
import growing_up
import like_finds_like
import living_together
import making_it_last
import measure_coupling as measure
import nature_and_economy
import other_countries
import owning
import rival_ideas
import sharing
import sick_pay
import slumps
import way_there
import who_pays
from care_currency import BASIC
from coupling import shocks
from coupling.voting import KINDS, Voters
from coupling.world import World
from who_decides import JOBS

EXPECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests_expected.json")
PEOPLE, YEARS = 600, 25
LOOK_AT = ["savings", "health", "capacity", "wage", "shortfall", "hours", "owed", "mortgage",
           "shares", "price", "debt", "tax", "wage_level", "weak"]


def sick(number, **rules):
    return sick_pay.build(sick_pay.fitting(9)[number], **rules)


def world(number, budget="by budget", **rules):
    return slumps.build(slumps.fitting(6)[0][number], budget, **rules)


SOCIETIES = {
    "v0.9 care": lambda: sick(0),
    "v0.9.1 Hearts": lambda: sick(1, hearts=True),
    "v0.9.3 no sick pay": lambda: sick(2, **sick_pay.NONE),
    "v0.9.3 job guarantee": lambda: sick(3, **JOBS),
    "v0.9.3 basic income": lambda: sick(4, **{**BASIC, "guarantee": 0.95}),
    "v0.10 living nature": lambda: sick(5, nature=True, nature_rule="neighbours"),
    "v0.11 trust, late state": lambda: sick(6, trust=True, public_jobs="government"),
    "v0.12 children": lambda: growing_up.society("hardly any safety net",
                                                 growing_up.fitting(4)[0][1]),
    "v0.13 homes and debts": lambda: owning.build(owning.fitting(4)[0][0], "by resources",
                                                  **owning.SOCIETIES["full basic income"]),
    "v0.14 owned by workers": lambda: world(0, **slumps.SOCIETIES["owned by workers"]),
    "v0.15 together": lambda: sharing.build(slumps.fitting(6)[0][1], "by budget", "together"),
    "v0.21 couples": lambda: living_together.build(living_together.fitting(3)[1]),
    "v0.21 couples, basic income": lambda: living_together.build(
        living_together.fitting(3)[0], **living_together.BASE, guarantee_by_need=True),
    "v0.21.1 partners alike": lambda: living_together.build(like_finds_like.fitting(3)[1]),
    "v0.22 nature, limits and a charge": lambda: slumps.build(
        nature_and_economy.fitting(3)[1], **{**nature_and_economy.WHOLE, "nature": True,
                                             **nature_and_economy.BOTH_KINDS}),
    "v0.17.1 owners can leave": lambda: world(2, **other_countries.MOVES),
    "v0.17.1 fixed krona": lambda: world(3, **{**other_countries.MOVES, "krona": "fixed"}),
}


def summary(w):
    """A society in some numbers: averages, and how much people differ."""
    found = {}
    for name in LOOK_AT:
        x = np.asarray(getattr(w, name), float)
        found[name] = [float(x.mean()), float(x.std())]
    found["secure"] = [float(w.secure().mean()), float(w.employed.mean())]
    return found


def live(settings):
    w = World(settings, PEOPLE, 7)
    for month in range(12 * YEARS):
        if month == 200 and settings.companies:
            shocks.hit(w, "slump", None)
        w.one_month()
    return w


def change(way, how=None, **rules):
    """Twelve years as today, and then twelve years of a change, with or without elections"""
    w = World(world(4, **{**other_countries.MOVES, **rules}), PEOPLE, 8)
    for _ in range(144):
        w.one_month()
    if how is None:
        who_pays.live(w, way, 12)
    else:
        making_it_last.live(w, way, how, 0, None, 8, 12)
    return w


BOTH, MILD = who_pays.BOTH, {**who_pays.BOTH, **who_pays.MILD}
CHANGES = {
    "v0.16 fund and base": lambda: change(BOTH),
    "v0.17 four taxes": lambda: change({**BOTH, **who_pays.ALL}),
    "v0.17 base by need": lambda: change({**way_there.FUND, **way_there.NEED, **way_there.PAYS}),
    **{f"v0.18 votes: {kind}": (lambda kind=kind: change(MILD, {"kind": kind})) for kind in KINDS},
    "v0.19 low pay rises": lambda: change(BOTH, base_moves_pay=0.39),
    "v0.19 landlords": lambda: change(BOTH, rents_take=1 / 3),
    "v0.24 land tax, next owner": lambda: change(
        {**BOTH, **who_pays.LAND, "land_spares": "owners"}, {}, owners_move=0.03, land_locks=0.5),
    "v0.19 forgotten land tax": lambda: change({**BOTH, **who_pays.LAND}, land_noticed=0.0),
}


def all_numbers():
    return {**{k: summary(live(build())) for k, build in SOCIETIES.items()},
            **{k: summary(run()) for k, run in CHANGES.items()}}


class Tests(unittest.TestCase):
    def test_old_checks(self):
        """Those of check.py: v0.6.2, prices, books, goods, benefits, misspellings"""
        _, passed = check.run_all(quiet=True)
        self.assertTrue(passed)

    def test_societies_end_where_they_did(self):
        with open(EXPECTED) as f:
            expected = json.load(f)
        found = all_numbers()
        self.assertEqual(set(found), set(expected))
        for society, numbers in expected.items():
            for name, usual in numbers.items():
                with self.subTest(society=society, what=name):
                    np.testing.assert_allclose(found[society][name], usual, rtol=1e-6, atol=1e-9)

    def test_nothing_from_nothing(self):
        """Money, goods and books add up, also with everything switched on at once"""
        rules = {"base_moves_pay": 0.39, "rents_take": 1 / 3, "krona": "fixed", "fear": 0.02}
        w = change({**BOTH, **who_pays.ALL, **JOBS}, **rules)
        for error in (w.books_error, w.goods_error, w.money_error):
            self.assertLess(error, 1e-9)

    def test_twins_are_alike(self):
        """Two societies with the same rules, people and luck have the same history"""
        a = World(world(1, **other_countries.MOVES), 400, 3)
        for _ in range(60):
            a.one_month()
        b = copy.deepcopy(a)
        for w in (a, b):
            for _ in range(60):
                w.one_month()
        np.testing.assert_array_equal(a.savings, b.savings)
        self.assertEqual(a.price, b.price)

    def test_couples_are_two(self):
        """Whoever lives with someone is lived with by the same person, and they share a home"""
        w = World(living_together.build(living_together.fitting(3)[2], **living_together.WEAK),
                  1001, 5)
        for month in range(150):
            w.one_month()
            np.testing.assert_array_equal(w.mate[w.mate], np.arange(w.n))
            for home in (w.homeless, w.rent_debt, w.poor_home):
                np.testing.assert_array_equal(home, home[w.mate])
        self.assertTrue(0.5 < (~w.alone).mean() < 0.7)
        for error in (w.books_error, w.goods_error, w.money_error):
            self.assertLess(error, 1e-9)

    def test_partners_alike(self):
        """The same pay and the same luck with jobs are handed out, but partners get more alike"""
        numbers = {**living_together.fitting(3)[1], "partners_alike": 0.5, "same_luck": 0.5}
        a = World(living_together.build({**numbers, **like_finds_like.BY_AGE}), 2000, 6)
        b = World(living_together.build(numbers), 2000, 6)
        for trait in ("wage", "job_luck"):
            np.testing.assert_allclose(np.sort(getattr(a, trait)), np.sort(getattr(b, trait)))
        self.assertLess(like_finds_like.couples(a)[0], 0.15)
        self.assertGreater(like_finds_like.couples(b)[0], 0.35)

    def test_undone_is_undone(self):
        """A change that is voted away at once leaves no fund, no base and no new taxes behind"""
        w = change(who_pays.BOTH, {"begins": 0.2})
        self.assertEqual((w.s.guarantee, round(w.all_own, 9), w.s.top_tax), (0, 0, 0))

    def test_votes(self):
        """More votes when people gain, fewer with a campaign, and none are counted twice"""
        w = World(world(0, **other_countries.MOVES), 400, 2)
        for _ in range(12):
            w.one_month()
        shares = {}
        for gain in (-0.05, 0.05):
            for money in (0.0, 0.15):
                voters = Voters(w, money=money)
                for _ in range(12):
                    voters.month(w)
                voters.year_ends(w)
                voters.share = np.full(w.n, gain)
                shares[gain, money] = voters.election(w, 1.0)[0]
        self.assertGreater(shares[0.05, 0.0], shares[-0.05, 0.0])
        self.assertGreater(shares[-0.05, 0.0], shares[-0.05, 0.15])
        self.assertTrue(all(0 < x < 1 for x in shares.values()))

    def test_trade_does_not_look_like_lack_of_nature(self):
        """Employers hire after how well things sell, also when a country trades. From v0.17.1 to
        v0.21.1 they looked at how much was bought abroad."""
        w = World(world(1, **other_countries.MOVES), 400, 4)
        for _ in range(24):
            w.one_month()
            self.assertEqual(w.nature_gap, 0)
        self.assertNotEqual(w.imports, w.exports)

    def test_nature_abroad(self):
        """What is spared here is partly taken abroad instead, and less with a charge at the
        border. Money and goods still add up"""
        numbers, used = nature_and_economy.fitting(3)[2], {}
        for name, more in (("nobody abroad", {"nature_leaks": 0.0}), ("some", {}),
                           ("border", {"border": True})):
            w = World(slumps.build({**numbers, "nature_need": 0.3}, slumps.SWEDISH,
                                   **{**nature_and_economy.WHOLE, **more}), 600, 7)
            for _ in range(24):
                w.one_month()
            w.s = w.s.with_changes(nature=True, **nature_and_economy.BOTH_KINDS)
            nature_and_economy.nature.start(w)
            for _ in range(24):
                w.one_month()
            used[name] = w.raw_abroad
            for error in (w.books_error, w.goods_error, w.money_error):
                self.assertLess(error, 1e-9)
        self.assertEqual(used["nobody abroad"], 0)
        self.assertTrue(0 < used["border"] < used["some"])

    def test_what_is_enough(self):
        """People make more each hour. If enough stays where it is they work less; if it moves they
        make more goods. For those who are content it does not move."""
        import more_than_goods
        import nature_and_economy as economy
        numbers = more_than_goods.fitting(5)[4]
        w = World(slumps.build(numbers, slumps.SWEDISH, **economy.WHOLE), PEOPLE, 4)
        for _ in range(60):
            w.one_month()

        def lived(years=20, **rules):
            x = copy.deepcopy(w)
            x.s = x.s.with_changes(nature=True, gains=0.02, **rules)
            economy.nature.start(x)
            for _ in range(12 * years):
                x.one_month()
            for error in (x.books_error, x.goods_error, x.money_error):
                self.assertLess(error, 1e-9)
            return x, x.output / x.n, x.hours[x.employed].mean() * x.auto_hours
        always, most, long = lived()
        self.assertAlmostEqual(always.richer, 1.02 ** (239 / 12), places=9)
        moves, more, shorter = lived(wants="move")
        stays, less, short = lived(wants="still")
        self.assertTrue(less < more < most)
        self.assertTrue(short < shorter < long)
        self.assertGreater(moves.enough.mean(), stays.enough.mean())
        content, _, _ = lived(wants="move", wants_still=1.0)
        np.testing.assert_allclose(content.enough, stays.enough)
        week, _, _ = lived(wants="move", gains_as_time=1.0)
        self.assertAlmostEqual(week.richer, 1.0, places=9)
        self.assertAlmostEqual(week.auto_hours, 1.02 ** (-239 / 12), places=9)

    def test_a_limit_on_what_we_use(self):
        """What was taken abroad counts, too. Basic needs come first, and rations are for all."""
        import a_fair_share
        import more_than_goods
        import nature_and_economy as economy
        numbers = more_than_goods.fitting(5)[4]
        w = World(slumps.build(numbers, slumps.SWEDISH, **economy.WHOLE), PEOPLE, 4)
        for _ in range(60):
            w.one_month()

        def lived(way, years=30):
            x = copy.deepcopy(w)
            rows, _, errors = economy.live(x, way, {}, look=a_fair_share.look)
            self.assertLess(max(errors), 1e-9)
            return x, rows[years - 1]
        we_use, may, alone = (a_fair_share.SEEN.index(k) for k in ("we use", "may use", "secure"))
        plain, nothing = lived({})
        free, third = lived(a_fair_share.THIRD)
        self.assertLess(third[we_use], 1.05 * third[may])
        self.assertLess(third[we_use], 0.6 * nothing[we_use])
        self.assertGreater(third[alone], nothing[alone] - 0.03)
        self.assertGreater(free.charge_paid, 0)
        rations, _ = lived({**a_fair_share.THIRD, **a_fair_share.RATIONS})
        self.assertEqual(rations.charge_paid, 0)
        held = rations.cut > 1e-9
        self.assertTrue(0 < held.sum() < w.n)
        most = rations.goods_each[held]                       # nobody who is held back gets more
        self.assertLess(most.max() - most.min(), 0.2 * most.mean())

    def test_a_land_tax_for_the_next_owner(self):
        """Those who own a home when it starts pay nothing, but it is worth less. The others pay."""
        def lived(years=6, **more):
            w = World(world(4, **{**other_countries.MOVES, "owners_move": 0.05, **more}), PEOPLE, 8)
            for _ in range(24):
                w.one_month()
            price = w.land_value
            w.s = w.s.with_changes(land_tax=0.5, land_to_all=0.0)
            for _ in range(12 * years):
                w.one_month()
            self.assertLess(w.money_error, 1e-9)
            self.assertLess(w.books_error, 1e-9)
            return w, w.land_value / price
        at_once, cheaper = lived()
        kinder, as_cheap = lived(land_spares="owners")
        old = kinder.from_before & kinder.owns_home
        self.assertTrue(0 < old.sum() < kinder.owns_home.sum())
        self.assertEqual(kinder.land_bill[old].max(), 0)
        self.assertGreater(kinder.land_bill[kinder.owns_home & ~old].min(), 0)
        self.assertGreater(at_once.land_bill[at_once.owns_home].min(), 0)
        self.assertLess(max(cheaper, as_cheap), 0.7)
        locked, _ = lived(land_spares="owners", land_locks=1.0)
        self.assertGreater(locked.moves_missed, 0)
        self.assertGreater((locked.from_before & locked.owns_home).sum(), old.sum())
        capped, _ = lived(land_cap=0.03)
        has = capped.earnings + capped.support + capped.other_income
        self.assertLess(capped.land_bill.sum(), at_once.land_bill.sum())
        self.assertLess(capped.land_bill.sum(), 0.05 * has.sum())
        unaware, as_dear = lived(land_noticed=0.0)
        self.assertGreater(as_dear, 0.7)

    def test_living_nature_and_people(self):
        """A worn nature near home means more poor health and less joy. People get used to a rule
        while it is there, and those who love nature want less protection when it is gone."""
        numbers, ill, joy = nature_and_economy.fitting(3)[0], [], []
        for alive in (0.2, 0.8):
            w = World(slumps.build({**numbers, "nature_heals": 0.5}, slumps.SWEDISH,
                                   **nature_and_economy.WHOLE), 1000, 3)
            for _ in range(24):
                w.one_month()
            w.s = w.s.with_changes(nature=True)
            nature_and_economy.nature.start(w)
            voters = nature_and_economy.KINDS["habit"](w)
            voters.loves, voters.rule_habit = 0.625, 0.10
            voters.lives_with_it(w, 1.0)
            for _ in range(60):
                w.alive[:] = alive
                w.one_month()
            ill.append(w.health.mean())
            joy.append(nature_and_economy.nature.joy(w).mean())
            voters.liked = voters.idea = 0.0
            voters.lives_with_it(w, 1.0)
            joy.append(voters.idea.mean())
        self.assertLess(ill[0], ill[1])
        self.assertLess(joy[0], joy[2])
        self.assertLess(joy[1], joy[3])
        self.assertAlmostEqual(voters.rule_used, 0.64)
        voters.lives_with_it(w, 0.0)
        self.assertLess(voters.rule_used, 0.64)

    def test_measure_finds_what_we_put_in(self):
        """The measure of coupling gives back couplings that we have made up"""
        luck = np.random.default_rng(4)
        direct = luck.uniform(0, 0.25, (5, 5))
        np.fill_diagonal(direct, 0)
        own = luck.uniform(2, 12, 5)
        found = measure.Coupling(measure.from_direct(direct, own))
        np.testing.assert_allclose(found.direct, direct, atol=1e-12)
        np.testing.assert_allclose(found.total, found.own * (1 + found.spread))
        self.assertAlmostEqual(found.loops, max(abs(np.linalg.eigvals(direct))))

    def test_measure_reads_a_file(self):
        """Made-up people for whom trouble in one area brings trouble in the other a year later"""
        luck, pull = np.random.default_rng(5), np.array([[0.4, 0.0], [0.3, 0.2]])
        rows, now = ["person,time,work,health"], luck.random((8000, 2)) < 0.2
        for year in range(6):
            rows += [f"{k},{year},{int(a)},{int(b)}" for k, (a, b) in enumerate(now)]
            now = luck.random((8000, 2)) < 0.1 + now @ pull.T
        rows.append("only once,0,1,1")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "people.csv")
            with open(path, "w") as f:
                f.write("\n".join(rows))
            trouble, areas, left_out = measure.read(path)
        self.assertEqual((areas, left_out), (["work", "health"], 1))
        found = measure.Coupling(measure.from_survey(trouble), areas)
        np.testing.assert_allclose(found.spread, [0.3 / 0.8, 0], atol=0.03)

    def test_conclusions_have_answers(self):
        """The rival ideas and the conclusions they are to try are there, under known names"""
        self.assertEqual(set(rival_ideas.KINDS), set(KINDS))
        self.assertIn(rival_ideas.COMES, rival_ideas.VOTED)


if __name__ == "__main__":
    if "--accept" in sys.argv:
        numbers = all_numbers()
        with open(EXPECTED, "w") as f:
            json.dump(numbers, f, indent=1)
        print("Kept today's numbers in tests_expected.json")
    else:
        unittest.main()
