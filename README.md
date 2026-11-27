# Does My Training Predict My Race Times?

**Swim training load, tapering, and race performance: a personal machine learning project**

Kornelia Buszka · West Virginia University, John Chambers College of Business and Economics
BUDA 451, Project 3 · Fall 2026

---

## Overview

As a collegiate swimmer, I raced for a club in Poland, then for Lindenwood University, then for WVU. I wore a Polar heart-rate sensor through much of my training. This project combines my **race results** with my **training data** to answer one question:

> **How does my training in the weeks before a swim meet, especially tapering, affect my race times?**

A **taper** is a planned reduction in training volume before a major competition, designed to reduce fatigue while keeping fitness.

The project uses three machine learning methods: **K-means clustering**, **decision trees**, and a **neural network (MLP)**. All models are evaluated with **leave-one-meet-out cross-validation**, so every prediction is made on a meet the model has never seen.

## Key findings

| | |
|---|---|
| 🏊 **Tapering shows up clearly** | Races with no taper were **3.9%** slower than my season best, compared with **~1.5%** after a taper. |
| 📊 **Clustering** | My 124 training weeks fall into *light/taper*, *moderate* and *heavy* weeks. Races after a heavy week averaged **3.8%** off season best, versus **1.5%** after a light week. |
| 🌳 **Decision tree** | Using meet context (championship or not, pool type, distance), the tree reached **0.73 balanced accuracy** on unseen meets. Adding training features dropped it to **0.50**. |
| 🧠 **Neural network** | Best error was **1.06** percentage points (meet context only), against **1.55** for the baseline. Adding training features made it *worse* (1.35). |

**Conclusion:** tapering clearly goes together with faster swims, but training numbers did **not** help predict race times at new meets. I tapered for championships and trained through dual meets, so with 49 races the models can't separate *"I was rested"* from *"it was a championship"*. The simpler signal, championship or not, wins. The neural network matched the decision tree but didn't beat it, which is typical for small datasets.

<p align="center">
  <img src="images/taper_vs_performance.png" width="48%" alt="Taper ratio vs. % off season best">
  <img src="images/performance_by_week_type.png" width="48%" alt="Race performance by type of week before the race">
</p>
<p align="center">
  <img src="images/training_week_clusters.png" width="80%" alt="2023-24 season: weekly training coloured by cluster">
</p>

## Data

| Source | What it contains | Size |
|---|---|---|
| [SwimCloud](https://www.swimcloud.com/) | Individual race results: event, pool type, time, meet, date | 109 swims (2018–2025), 50 and 100 freestyle |
| Polar Verity Sense (Polar Flow export) | Each workout: duration, heart rate, time in heart-rate zones, cardio load | 690 workouts (2021–2026) |
| Apple Health export | Daily steps, walking metrics, time in bed | Used for exploration only |

### How performance is measured

Each swim is compared with **my best time for the same event, pool type and season**:

```
% off season best = 100 × (time / season best time − 1)
```

I first tried comparing against my **career best**, but that mostly measured *which era* a swim came from (none of my WVU swims were within 2% of my career best). The season-relative target removes this long-term trend.

### Features (computed from Polar for each race)

| Feature | Meaning |
|---|---|
| `hours_28d`, `sessions_28d` | Training volume in the 4 weeks before the race |
| `taper_ratio` | Load in the last 7 days ÷ average weekly load over 28 days (≈1.0 = no taper, <0.6 = real taper) |
| `hard_min_14d` | Minutes in heart-rate zones 4–5 in the last 2 weeks |
| `days_rest` | Days since the last recorded workout |
| `championship`, `SCY`, `LCM`, `distance_100` | Meet context: meet type, pool type, distance |

## Results

**Decision tree:** predicting a "fast" swim (within 1% of season best). The metric is balanced accuracy, where guessing scores 0.50.

| Features | Balanced accuracy |
|---|---|
| Always guess the majority class | 0.50 |
| Meet context only | **0.73** |
| Training only | 0.41 |
| Context + training | 0.50 |

**Regression:** predicting % off season best. The metric is mean absolute error in percentage points; lower is better.

| Model | Meet context only | Training only | Context + training |
|---|---|---|---|
| Baseline (always predict the average) | 1.55 | 1.55 | 1.55 |
| Linear regression (ridge) | 1.42 | 1.60 | 1.67 |
| Decision tree (depth 2) | **1.03** | 1.62 | 1.26 |
| Neural network (MLP, 5-seed ensemble) | 1.06 | 1.54 | 1.35 |

<p align="center">
  <img src="images/model_comparison.png" width="80%" alt="Prediction error on held-out meets">
</p>

## Repository structure

```
├── README.md
├── Swim_Training_vs_Race_Performance.ipynb   # main analysis (with outputs)
├── scripts/
│   ├── unpack_health.py    # Apple Health export.xml → CSV tables
│   ├── unpack_polar.py     # Polar Flow export → workouts CSV
│   └── build_races.py      # SwimCloud results → races table + training features
├── images/                 # charts used in this README
└── data/                   # not included (see Privacy)
```

## How to run

```bash
pip install pandas numpy scikit-learn matplotlib openpyxl jupyter
jupyter notebook Swim_Training_vs_Race_Performance.ipynb
```

The notebook reads `Swim_Health_Project_Data.xlsx` (sheets **Races** and **Polar Workouts**) from the same folder and runs in about 2–3 minutes. Built with Python 3.13 and scikit-learn 1.9.

**To use your own data:**
1. Export your data from Polar Flow and from Apple Health (Health app → profile picture → Export All Health Data).
2. Unpack the exports into CSV tables:
   ```bash
   python scripts/unpack_polar.py path/to/polar_export_folder   # → polar_sessions.csv
   python scripts/unpack_health.py path/to/export.xml           # → daily.csv, workouts.csv, records.csv
   ```
3. Copy your race history from SwimCloud's *Event progression* pages into a text file (one `## 50 Free SCY` header per event, then one tab-separated row per swim: time, flag, meet, date), then run:
   ```bash
   python scripts/build_races.py progression_raw.txt polar_sessions.csv   # → races.csv
   ```
4. The notebook expects an Excel workbook with two sheets: **Races** (`Date`, `Season`, `Team`, `Event`, `Course`, `Time`, `Time (s)`, `Meet`, `Meet type`) and **Polar Workouts** (`Start`, `Sport`, `Duration (min)`, `Cardio load`, `Avg HR (bpm)`, `HR zone 4 (min)`, `HR zone 5 (min)`). Build these from `races.csv` and `polar_sessions.csv`.

## Privacy

This project uses my own personal data. **The raw exports and the full data workbook are not included in this repository**, because they contain health records and personal details. The notebook includes its outputs, so you can see all results without the data. Race results are already public on SwimCloud.

## Limitations

- **Small dataset:** 49 races from 22 meets, and only 50/100 freestyle events.
- **Polar gap:** there is no Polar data from mid-2022 to spring 2023, including my fastest season.
- **Polar not worn at every practice:** recorded training is lower than real training.
- **Unmeasured factors:** racing suits, shaving, illness, travel, dryland training and competition level.
- **Taper and meet type are confounded:** I tapered almost only for championships.

## Next steps

- Add backstroke, butterfly and 200 free results to roughly double the races from 2023–2025.
- Pull Polar workouts automatically with the Polar AccessLink API instead of manual exports.
- Look for dual meets with rest, or championships without it, to separate the taper effect from the meet effect.

## Acknowledgments

Thanks to Professor Nathan Garrett for approving and supporting this project in BUDA 451.

## Author

**Kornelia Buszka**, Management Information Systems, Applied AI, and Data Analytics, West Virginia University
[LinkedIn](https://www.linkedin.com/in/kornelia-buszka/)
