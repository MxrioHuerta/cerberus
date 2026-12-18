# Energy Balance: targets, rates, and calibration

Depth for turning weight/height/age/sex + a goal weight into a calorie target, and for correcting
that target from real data. No user-specific numbers here; those live in `salud.meta`.

## BMR (Mifflin-St Jeor)

```
hombres: 10*kg + 6.25*cm - 5*edad + 5
mujeres: 10*kg + 6.25*cm - 5*edad - 161
```

Activity factor to get TDEE (state which one you used — it moves the target a lot):

| factor | when it applies |
|---|---|
| 1.2 | sedentary: desk work, no training yet (the honest default for someone starting) |
| 1.375 | light: 1-3 sessions/week |
| 1.55 | moderate: 3-5 sessions/week |
| 1.725 | hard: 6-7 sessions/week |

## Rate ↔ deficit

1 kg of fat ≈ **7,700 kcal**, so `deficit kcal/dia × 7 / 7700 = kg/semana`.

| rate | daily deficit | verdict |
|---|---|---|
| 0.25 kg/sem | ~275 kcal | slow but invisible; good for maintenance phases |
| 0.5 kg/sem | ~550 kcal | recommended band — sustainable for someone with a job |
| 0.75 kg/sem | ~825 kcal | possible short-term, usually abandoned by month 2 |
| 1 kg/sem | ~1,100 kcal | not a target for a beginner; muscle loss and rebound |

Sanity floor: never recommend a target under roughly BMR. Report a round number or a small range,
not a precise figure — the estimate is ±10% anyway.

## BMI checks worth stating out loud

`IMC = kg / m²`. The top of "normal" is 25, so the max weight for a given height is `25 * m²`: an
objective stated as a round number (e.g. 75 kg) can still leave someone above the normal band, and
saying so is useful information, offered once, without pushing.

## Calibration loop (the part that makes device accuracy irrelevant)

1. Predict: with the deficit set, the expected loss is known in kg/week.
2. After 2-3 weeks of logged weights, compare `predicho vs real` using the weekly averages, not
   single days (water weight swamps day-to-day noise).
3. Correct: every ~0.1 kg/week of mismatch ≈ 110 kcal/day of error in the estimate. Adjust the
   intake target, not the goal.
4. Recompute BMR as weight drops (Mifflin scales ~10 kcal per kg per day) or the target drifts
   upward and the loss stalls.
5. Plateaus of 2+ weeks with adherence intact mean the estimate is wrong, not that the person is
   failing — say that plainly, with the numbers.
