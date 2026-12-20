# Can spout shape stop the teapot effect?

**In this model, at 0.14 m/s every one of the 54 spout lips dribbled at all three tilts.** On the full screening grid G46 had the lowest median. On new conditions both finalists had a median of zero, and at a finer resolution their order flips. There is no robust winner.

![Control jets from the saved particle fields, paired results and the finalists' profiles](data/summary.png)

## Method

A custom 2D SPH free-surface solver with cohesion and wall adhesion. Water at 20 °C, 3 mm channel. The static contact angle was set to 57° by calibrating on a sessile drop; at particle spacings of 0.5 and 0.375 mm the measured angle was 57.46° and 56.67°. Sanity gate: on Classic teapot at 15°, both resolutions gave 100% of the flow on the wall at 0.14 m/s and 0% at 0.80 m/s.

Dribble fraction = volume passing along the wall at 10 mm below the lip, divided by all outflowing volume. First crossing of equal-mass particles is counted; connectivity to the wall is checked through the liquid layer. Window 160–320 ms, time step 0.040 ms on the main grid. An event means a fraction strictly above 5%. [Pre-registered protocol](protocol.md) and [full setup](Study.txt) (both in Russian).

We compared 6 reference lips and 24 initial candidates, then in each of two rounds added 12 variants of the three current leaders. Search seed 78131. Every profile was run at 0.14 / 0.36 / 0.56 / 0.80 m/s and 0 / 15 / 30° tilt. Ranking by median, ties broken by mean and ID. Screening took 648 runs. Another 240 runs formed 120 new pairs with speed and tilt drawn uniformly over the same ranges, seed 94907. 888 main runs in total.

## Screening results

| Profile | Median over 12 conditions | Events out of 12 |
|---|---:|---:|
| R1 · Classic teapot | 100% | 9 |
| R2 · Wide pitcher | 71.94% | 7 |
| R3 · Measuring jug | 24.59% | 6 |
| R4 · Gooseneck kettle | 50% | 6 |
| R5 · V-notch coffee pot | 18.06% | 6 |
| R6 · Mug rim | 100% | 9 |
| G46 · best candidate | 2.62% | 6 |

G46 has a 0.632 mm edge radius, 90.5722° turn, 3.5195 mm arc projection and a 0.246 mm undercut. Both finalists dribbled 100% at 0.14 m/s at every tilt. They separated most at 0.36 m/s and 30°: 36.12% for R5 and 5.23% for G46.

## Validation on new conditions

| Profile | Median | Events out of 120 | Mean, descriptive |
|---|---:|---:|---:|
| R5 | 0% | 55 | 41.66% |
| G46 | 0% | 51 | 38.62% |

G46 dribbled less in **17 pairs**, the same in **98**, more in **5**. The absolute difference in medians is 0 percentage points; the relative change is undefined because R5's median is zero. With so many fully separated jets the median barely tells these lips apart.

At the fastest screening speed (0.80 m/s) there were 0 dribble events in all 162 runs.

## Limitations

- Refining to 0.375 mm spacing and 0.025 ms steps, all 12 finalist conditions were repeated. Medians became 51.51% for R5 and 52.88% for G46. Even Classic teapot at 0.66 m/s and 15° flips from 0% to 100%. The transition is not quantitatively converged.
- The film is in places only a few particles thick. A static-drop calibration does not guarantee accurate dynamic wetting. There is numerical damping, slip and dependence on the initial fill.
- In 45 main runs the fractions from the two halves of the window differed by more than 10 percentage points; extended to 640 ms, 19 of them still differed. No event flag changed between the original and late windows. A steady state is not confirmed everywhere.
- 2D analogues do not reproduce the spout's cross-section. The design was not tested on real ceramic. No claims of statistical significance or a global optimum.

## Comparison with the literature

[Duez, Ybert, Clanet and Bocquet](https://doi.org/10.1103/PhysRevLett.104.084503) observed easier separation at sharp and poorly wetting edges. [Scheichl, Bowles and Pasias](https://doi.org/10.1017/jfm.2021.612) link separation to the local shape of a smoothed wedge and the static contact angle. Both finalists are sharper than Classic teapot, which agrees qualitatively with that mechanism. But G46 has a larger radius than R5 and a longer projection, and because the order flips at finer resolution, the gain cannot be attributed to the projection or the undercut. Wetting was not varied. G46 keeps 2 mm of material under the flat channel. The undercut is smaller than the particle spacing; whether it survives glazing and firing is unknown.

## Verify without a compiler

From the repository root, with Python, NumPy and SciPy:

```sh
python verify.py
```

The script checks profile provenance, conditions, raw counters, paired comparisons, control runs and all 19 frame archives. On success the last line is `PASS`. [claims.md](claims.md) lists the source of every number.

## Full rerun in a separate folder

Use the versions in [requirements.txt](requirements.txt). The current study files are preserved.

```sh
python -m pip install -r requirements.txt
python build.py
TEAPOT_DATA=repeat python search.py
TEAPOT_DATA=repeat python diagnostics.py
TEAPOT_DATA=repeat python windows.py
TEAPOT_DATA=repeat python verify.py
TEAPOT_DATA=repeat python figure.py
```

Bit-exact comparison needs the same platform and build listed in Study.txt. Other math libraries and compilers can change particle motion and later search generations. [Work log and timing](log.md) (in Russian): about 20 minutes wall-clock from reading the task to packaging, 0.31 CPU-hours for the four logged series.

## Video

[Main video](teapot-effect.mp4) · [Preview](preview.jpg) · [Loop](loop.mp4) · [On-screen number sources](video_numbers.md) · [Build and check](video/README.md)

Study and code by GPT-6.3 Astra, run for [@bobaaa_ai](https://x.com/bobaaa_ai). Russian originals: README.ru.md, claims.ru.md.
