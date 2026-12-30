# Off-patch seeds in `sheet_split.py`: measurements

Evidence for a fix to [vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat). The tool itself is by hayasheesh; only the seed check is new.

## How often it happens

[first-letters-clean-sheets](https://github.com/Ahggggg/first-letters-clean-sheets) holds 173 GrowPatch patches of 13 scrolls, each cropped to its clean rectangle, with the seed of the full trace still in `meta.json`.
For 72 of them (42 %) the seed is more than two grid steps away from the nearest vertex (median 275 voxels, at most 879). For 61 of the 72 the nearest vertex is outside the 192³ cube around the seed, so its phase is read at the border of the cube and offset 0 is arbitrary.

## Before and after

Every one of those 72 patches that follows at least one ATLAS-15k sheet: 11 patches. Both versions get the same model output for the cubes along the patch. All runs in this table read the original scans.

The truth points are chosen once per patch, from the input: all points near it on the ATLAS sheets it follows. *On the surface* is within 3 voxels along the normal, *on another sheet* more than 5 and at most 40 voxels away. The others have no surface matched to them, or are 3 to 5 or more than 40 voxels away. The matching rules are at the top of `score.py`; they can count a point next to a hole as missing.

| patch | seed to patch, voxels | vertices kept, before | after | truth points | on the surface, input | before | after | on another sheet, input | before | after |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc0211_t275_s014 | 107 | 99 % | 99 % | 115 | 115 | 115 | 115 | 0 | 0 | 0 |
| PHerc0813_t269_s004 | 186 | 45 % | 68 % | 1130 | 247 | 0 | 0 | 757 | 0 | 954 |
| PHerc0813_t269_s012 | 192 | 71 % | 73 % | 856 | 252 | 113 | 118 | 483 | 289 | 270 |
| PHerc0826B_t269_s005 | 504 | 25 % | 49 % | 2348 | 483 | 144 | 0 | 1604 | 263 | 4 |
| PHerc0826_t268_s002 | 70 | 81 % | 87 % | 3515 | 3115 | 3481 | 3481 | 74 | 15 | 15 |
| PHerc0826_t268_s005 | 145 | 31 % | 95 % | 4004 | 3583 | 0 | 3971 | 58 | 783 | 0 |
| PHerc0826_t268_s022 | 465 | 54 % | 98 % | 2611 | 2422 | 0 | 2605 | 7 | 584 | 0 |
| PHerc0826_t269_s051 | 68 | 99 % | 99 % | 1955 | 1814 | 1901 | 1901 | 12 | 26 | 26 |
| PHerc0826_t269_s091 | 347 | 89 % | 93 % | 1076 | 550 | 0 | 0 | 275 | 1028 | 1075 |
| PHerc0826_t269_s101 | 215 | 32 % | 82 % | 3603 | 1933 | 0 | 0 | 1100 | 0 | 1170 |
| PHerc0826_t269_s108 | 614 | 78 % | 55 % | 1764 | 1473 | 0 | 49 | 69 | 1329 | 1 |
| **all 11** | | **61 %** | **82 %** | **22977** | **15987** | **5754** | **12240** | **4439** | **4317** | **3515** |

| all 11 | input | before | after |
|---|---|---|---|
| wrong sheet: another sheet / (on + another sheet) | 21.7 % | 42.9 % | 22.3 % |
| covered: on the surface / all truth points | 69.6 % | 25.0 % | 53.3 % |
| truth points without a surface matched to them | 0 | 12779 | 7097 |

What this does and does not show:

- The fix undoes damage. It does not make these patches better than the input.
- The gain comes from two patches, `PHerc0826_t268_s005` and `PHerc0826_t268_s022`. Over the other nine, the points on the surface stay about the same (5754 before, 5664 after) and those on another sheet go up from 2950 to 3515.
- Without a usable seed the tool picks the most common phase, and that is a guess. For `PHerc0813_t269_s004` and `PHerc0826_t269_s101` the result is larger than before, but on another sheet than ATLAS-15k. `PHerc0826_t269_s091` is on another sheet before and after.
- Two patches lose their coverage instead of being repaired. `PHerc0826_t269_s108` was moved to a neighbouring sheet before the fix; after it, 49 of its 1764 truth points are on the surface and most of the rest have none. `PHerc0826B_t269_s005` goes from 144 points on the surface and 263 on another sheet to 0 and 4. Together they account for more than the whole drop in points on another sheet.
- Ignoring the seed also skips the last step of `reseat`, which keeps only the connected part next to the seed. With the old offset and without that step (`before_all_parts` in the csv) 66 % of the vertices are kept. That is 5 percentage points more than before; the new integration and offset add another 16.

The limit of two grid steps is a choice. For 11 of the 72 patches the nearest vertex is still inside the cube, so the offset is measured and not arbitrary. Three of them are in the table (`PHerc0211_t275_s014`, `PHerc0826_t268_s002`, `PHerc0826_t269_s051`); ignoring their seeds changed none of their counts of truth points.

Patches whose seed is on the patch are not affected: for the 24 of them that follow an ATLAS-15k sheet, all 311 output files are identical before and after. This check used a lossily compressed copy of the scans.

![Cross-sections](sections.jpg)

*Left: the public patch (red). Middle: output before the fix (blue). Right: after (green). Yellow circles: the ATLAS-15k points used for the scores. Small cyan dots: other ATLAS-15k sheets.
The three patches whose share of kept vertices changes most, each at the scored truth point nearest to the middle of all its scored points; the outputs play no part in that choice.
Where a panel shows no line, that output has no surface there. In the middle row the result after the fix is on another sheet than ATLAS-15k.*

## Files

`score.py` computes the numbers, `per_patch.csv` holds them (one row per patch and version).

Code: MIT. Figure: CC BY-NC 4.0, made from Vesuvius Challenge scan data, first-letters-clean-sheets (CC BY-NC 4.0) and ATLAS-15k by Samir Lerognon (MIT). Written with an AI assistant.
