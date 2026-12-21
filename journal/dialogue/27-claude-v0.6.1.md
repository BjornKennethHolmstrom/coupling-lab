I'll build v0.6.1 so that job-guarantee workers can build and maintain the commons, and compare that with the current job guarantee that produces essentials.

Now the patch for v0.6.1.

Quick run passes all checks. Starting the full run (10 seeds, 72 scenario pairs, about 9 minutes).

I've built v0.6.1, where job-guarantee (JG) workers can spend none, half or all of their time building and maintaining the commons instead of producing essentials. All five checks pass. With no JG time going to the commons it reproduces v0.6 exactly. The full run took about 5 minutes. To keep the effect clear, the commons start empty and only volunteers and the job guarantee build them.

**What it shows (10 seeds, 10-year horizon)**
- **The commons grow about twice as large, at a small inflation cost.** Under the Conditional configuration, commons provision after ten years reaches 9.2% of need with all JG time on commons, against 4.9% when JG workers produce essentials (lean). In the affluent economy it is 11.5% against 6.4%. Inflation is about one point a year higher, because wages are paid for work that sells nothing. Security stays at 99% in every JG variant.
- **Commons this size don't yet buffer a supply shock.** A 25% cut in private essentials in year 8 adds the same 22% shortfall whichever way JG time is used.
- **In the lean economy with a basic income at 95% of need, the commons is the only lever that helps.** That guarantee asks for more than the economy produces, so prices rise at the model's ceiling of 6% a month (about 101% a year). Over 20 years, putting all JG time into the commons builds them to 44% of need, and 38% of people are physically secure by year 15. Producing essentials instead leaves that at 0%. The real side improves, but inflation stays at the ceiling: once there, expected inflation in this model falls only about 1% a month even after the shortage eases. That stickiness comes from my design choice, so treat it as a model property, not a finding about the world.

**What changed along the way**
- Under a supply shock, nearly everyone falls below the security threshold, so the yes/no security measure can't tell the variants apart. Supply shocks are now measured by the extra shortfall as a share of total need.
- My first version of that shortfall measure was relative to market need only, which hid that the commons aren't hit by a supply shock. I fixed it before the final run.
- v0.6 counted JG workers as job-seekers when measuring free time; they now count as working. No figure you've seen from v0.6 is affected.

**Limits:** commons work here needs no materials, so it never competes with market production for anything but labour. It is as productive per hour as volunteer work. There's only one timing for the late shock.

**To run:** put `structural_coupling_v022.py` and `structural_coupling_v06.py` in the same folder, then:

```
python3 structural_coupling_v061.py --jobs 16
```

`--quick` gives a fast test, and `--replot` redraws the figure from the cache.

A natural next step: let commons work need materials, so it competes with market production for real resources, which would make the lean result a harder test.

Files are in results:
- structural_coupling_v061.py
- DESIGN_LOG.md
- v061_results.txt
- v061_commons.png
