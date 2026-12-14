# 4. How a depth camera measures distance

## What you will learn
- How an infrared depth camera turns a picture into distances
- What a depth picture looks like as data, and what "no reading" means
- Why depth cameras lose precision and thin objects at long range
- Why the rule you use to pick "the object" out of a box matters as much as the sensor

## Triangulation again, for every pixel
The depth camera on the JetHexa shines invisible (infrared) light onto the scene and looks at it with an infrared
camera a few centimetres to the side. Cameras of this kind either project a known dot pattern (*structured light*)
or compare two infrared cameras (*active stereo*). Either way, the idea is the same as the LiDAR's triangulation in
[lesson 3](03_how_lidar_measures_distance.md), done for every pixel at once: a point on a near surface shifts a lot
between the two viewpoints, a point on a far surface shifts only a little. That shift is called the **disparity** `d`:

    distance Z = f x B / d        (f = focal length in pixels, B = baseline between the two viewpoints)

Differentiate it and you get the key fact about depth cameras:

    error in Z ≈ (Z² / (f x B)) x error in d

The error grows with the **square** of the distance. Twice as far, about four times less precise. Far away, the camera
can only report distances in coarse steps.

## A depth picture as data
The lab stores each depth picture as a 320 x 240 PNG image where every pixel is a **distance in millimetres**;
**0 means no reading**. No reading happens when the surface is too close (closer than about 0.3 m on our robot), too
far, too dark or shiny for the infrared light, or hidden from one of the two viewpoints (the edge of an object
"shadows" the surface behind it).

The depth picture is lined up with the 640 x 480 colour picture (same view, half the size), so a box you draw on the
colour picture can be looked up in the depth picture by halving its corners. The lining-up is not perfect: in the
example data the object in the depth picture sat 2 to 15 colour pixels to the left of where it was in the colour
picture.

## From a box to one distance: two rules
A box drawn around an object always contains other things too: the floor, the wall behind, an edge of something
else. The program must decide which pixels are "the object". This lab has two rules, and comparing them is worth a
paragraph in your report.

**Example report rule** ([`example/scripts/fuse_compare.py`](../example/scripts/fuse_compare.py)): widen the box by
20 pixels left and right and 10 up and down (to cover the misalignment), then take the **nearest** group of at least
20 pixels lying within 15 cm of each other.

**Lab kit rule** ([`lab/robot/measure.py`](../lab/robot/measure.py), `depth_distance()`): use **exactly** your box,
sort its distances into 15 cm-deep slices and take the slice with the **most** pixels (at least 20).

Why the change? While testing the kit, a bin poking into the edge of a widened box gave 1.21 m while the box we were
measuring was at 1.56 m: "nearest" picked the bin. "Biggest surface" picks whatever fills most of your box, so the
rule now depends on you drawing a tight box. Neither rule is "right"; each fails in a different situation.

## From the example data
- From 3 to 6 ft the depth camera saw the object in every recorded set and changed by 0.9 cm or less over each 30 s
  recording.
- At 10 ft the thin traffic light mostly disappeared from the depth picture: 2066 of the 2448 pixels in the search
  window were blank and the rest were the wall behind. The "nearest group" rule then reported the wall, 7.80 m, for an
  object at 3.05 m. At 12 ft the camera gave no reading on the object at all.
- The wall readings fell on a few separate values (for example about 6.7, 7.2 and 7.8 m): the coarse steps predicted
  by the error formula above.

See Figures 4, 5 and 7 of the example report, or `example/results/fig_depth_grid.png` and `fig_depth_hist.png` after
running the example.

## Check your understanding
1. A depth camera has a distance error of 1 cm at 1 m. Using the square law, roughly what error do you expect at 4 m?
2. Give three reasons a depth pixel can read 0.
3. Your box contains your object (60 % of the pixels) and a closer chair leg along one edge (25 %). Which reading does
   each of the two rules give?
4. Why does the depth window have to be halved before it is used?

## Try it (no robot needed)
In `example/scripts/fuse_compare.py`, change `SEARCH_PX` from 20 to 0 and run
`.venv/bin/python scripts/fuse_compare.py data/sample_2026-11-02 my_try` from the `example/` folder. Which distances
change, and why? (Hint: the misalignment.) Put the setting back afterwards.

Next: [5. Combining two sensors](05_combining_two_sensors.md)
