# Report template: LiDAR vs depth camera

Write in plain language. Every number must come from your data (`my_results/summary.csv`), your data sheet or a
measurement you made. Put a figure number and a caption under every figure, and refer to it in the text.

## Cover page
Title, names, instructor, course, date of the test, date submitted. A one-line note on any AI use.

## Objectives
What did you set out to find? (One paragraph: which object, which distances and tilts, what you compare.)

## Introduction
- How does a LiDAR measure distance? What can it see and what not (the flat slice)?
- How does a depth camera measure distance? What are its limits?
- Why compare two sensors, and what does "fusing" them mean?

## Methods
- Equipment and software (robot, sensors, this kit, laptop, tape measure).
- Your set-up, with the measurements from the data sheet. A photo or sketch of the scene helps.
- How distance was measured with the tape (the rule).
- Each position you recorded (table), and how long.
- How each sensor's distance is worked out (from the README, in your own words), and any setting you changed.

## Results
- Table: from `summary.csv` (tape, tilt, LiDAR, depth, each minus tape, agree %).
- Figures: `fig_reading_vs_tape.png`, `fig_error_vs_tape.png`, `fig_depth_minus_lidar.png`, `fig_seen_agree.png`,
  `fig_tilt.png` (if any), and one or two `runs/*.png` pages that show something interesting.
- Describe what you see; do not explain yet.

## Discussion
- Where do the sensors agree? By how much, over which distances?
- Where do they disagree, and why do you think so? Point to the pictures (e.g. depth reading the wall, LiDAR slice
  missing the object after a tilt).
- How does tilt change each sensor? Is one more sensitive?
- Do both sensors read more or less than your tape? Could the tape rule or the sensors' positions explain it?
- Sources of error (table: source, what it affects, how big).
- Assumptions and limitations.

## Conclusion
The main findings in a few sentences, and what you would test next.

## References and appendices
The kit (this folder), any data sheets or articles you used. Appendix: your data sheet; extra figures.
