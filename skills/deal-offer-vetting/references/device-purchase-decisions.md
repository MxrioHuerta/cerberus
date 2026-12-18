# Device Purchase Decisions (highest value per peso, without brochure logic)

Depth for the "should I buy this gadget / which of these two" flow. Prices and sale dates are NOT
kept here — they expire. The rules below are what survives.

## Accuracy claims on wearables

- Independent validation: in the Stanford comparison of seven wrist devices against clinical
  indirect calorimetry (60 volunteers), **no device** estimated energy expenditure within 20%
  error; median error across tasks ran **27.4%–92.6%**. A systematic review of 158 publications
  concluded the same in one line: "for energy expenditure, no brand was accurate."
- Heart rate is a different story: most devices are within ~5% error, and the Apple Watch posted the
  lowest overall error in both HR and EE in that comparison.
- Consequence for advice: **"más preciso" is never a reason to pay more**, and a brand's marketing
  about calorie precision should be contradicted, politely, with the study. The system's own fix is
  calibration: compare the device's predicted weekly change against the scale and correct the
  intake target from the mismatch.
- Same logic applies to sleep-stage scores: independent testers rate Huawei's updated algorithm as
  "improved but still behind the competition" — do not sell a purchase on sleep staging either.

## Ecosystem friction (verify, don't assume)

- A device outside the phone's ecosystem syncs a SUBSET of data. Documented example: Huawei Health
  on iOS writes **weight and workout/motion data** to Apple Health (HealthKit) — step sync is
  reported broken and a resting-energy/basal stream is not part of the documented sync.
- Practical consequence: if the pipeline needs a number the device does not export (e.g. resting
  calories), derive it instead of asking the user to change devices — a computed BMR from the
  user's own weight/height/age/sex closes the gap.
- Always: confirm the sync in the first days after purchase and use the store's return window as
  the test period. State this as a precondition, not as a warning.

## Pre-purchase checklist

- [ ] Official price and same-day marketplace price both quoted, with the sale event's real end date.
- [ ] Previous generation priced (the 40-50% off last-year model is usually the answer).
- [ ] Percentage premium computed, then translated into the features he will actually use.
- [ ] The device's own app profile (weight, height, age, sex) configured before first use — a blank
      or resetting profile makes calorie figures absurd (a short run logged as ~125 kcal).
- [ ] Local warranty/version vs grey import, and seller reputation.
- [ ] Return window identified before paying.
- [ ] Decision expressed as a number threshold so the user's price closes it in one message.
