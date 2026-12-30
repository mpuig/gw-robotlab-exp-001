# EXP-001 · Motion completion and verified delivery

**Official comparison** · official suite · rendering: True

## How often does a controller finish its motion while the object misses the target?

| Controller | Misses among completed motions | M / N | D / N |
| --- | --- | --- | --- |
| nominal | 58/100 (58.0%) | 100/100 (100.0%) | 42/100 (42.0%) |
| wide | 27/100 (27.0%) | 100/100 (100.0%) | 73/100 (73.0%) |

## Method

A simulated Cartesian gripper attempts one transfer per episode (nominal: 40 mm, wide: 52 mm). The script runs to 8 s. M requires hold and measured parking within position, opening and velocity tolerances for 0.1 s. D requires all eight block corners inside the bin for 1 s continuously (tolerance 0.1 mm), evaluated every 0.002 s. D stays true after verification, even after an exit. Only the lateral starting offset varies across scenarios. Both controllers start from the same settled state per ID and differ in opening targets. One offset was sampled in each of 100 equal strata in [-20, 20) mm (PCG64 seed 20261229).

## Counts and disagreements

N counts valid episodes per controller. Cells use (M, D).

| Controller | Planned | Started | Valid | Invalid |
| --- | --- | --- | --- | --- |
| Total | 200 | 200 | 200 | 0 |
| nominal | 100 | 100 | 100 | 0 |
| wide | 100 | 100 | 100 | 0 |

| Controller | completed_delivered | completed_missed | incomplete_delivered | incomplete_missed |
| --- | --- | --- | --- | --- |
| nominal | 42 | 58 | 0 | 0 |
| wide | 73 | 27 | 0 | 0 |

| Controller | (1, 0) / N | (0, 1) / N | XOR / N |
| --- | --- | --- | --- |
| nominal | 58/100 (58.0%) | 0/100 (0.0%) | 58/100 (58.0%) |
| wide | 27/100 (27.0%) | 0/100 (0.0%) | 27/100 (27.0%) |

Timeouts overlap the cells; they are not additional outcomes.

| Controller | Motion timeout | Delivery timeout | Both | Inside at deadline | Exited after verification |
| --- | --- | --- | --- | --- | --- |
| nominal | 0 | 58 | 0 | 42 | 0 |
| wide | 0 | 27 | 0 | 73 | 0 |

## Time to first verified delivery

Delivered episodes only. Quantiles interpolate linearly between adjacent sorted times at zero-based rank (n − 1) × q. No time is imputed for a miss.

| Controller | n | Median (s) | p95 (s) |
| --- | --- | --- | --- |
| nominal | 42 | 5.266 | 5.266 |
| wide | 73 | 5.234 | 5.234 |

## Paired delivery

| Pairs | Both | Nominal only | Wide only | Neither |
| --- | --- | --- | --- | --- |
| 100 | 42 | 0 | 31 | 27 |

Wide minus nominal: **+31.00 percentage points**. Gained: S014, S015, S016, S017, S018, S019, S020, S021, S022, S023, S024, S025, S026, S027, S028, S029, S072, S073, S074, S075, S076, S077, S078, S079, S080, S081, S082, S083, S084, S085, S086. Lost: none.

Times below use only IDs delivered by both; differences are computed within each pair.

| Measure | n | Median (s) | p95 (s) |
| --- | --- | --- | --- |
| Nominal | 42 | 5.266 | 5.266 |
| Wide | 42 | 5.234 | 5.234 |
| Wide − nominal | 42 | -0.032 | -0.03 |

## Examples

- S001, nominal, -19.803590250 mm: completed_missed (M=1, D=0).

- S001, wide, -19.803590250 mm: completed_missed (M=1, D=0).

![Deadline frames for the disagreement examples](figures/disagreements.png)

## Outcomes by offset

![Outcome symbols by lateral offset and controller](figures/offset-outcomes.svg)

Vertical guides at ±8 and ±14 mm show static clearances for a 24 mm block with 40 and 52 mm openings, not dynamic predictions. Nearby symbols stack vertically.

| ID | Offset (mm) | Controller | Outcome |
| --- | --- | --- | --- |
| S001 | -19.803590250 | nominal | completed_missed |
| S001 | -19.803590250 | wide | completed_missed |
| S002 | -19.235487332 | nominal | completed_missed |
| S002 | -19.235487332 | wide | completed_missed |
| S003 | -18.836714936 | nominal | completed_missed |
| S003 | -18.836714936 | wide | completed_missed |
| S004 | -18.640145621 | nominal | completed_missed |
| S004 | -18.640145621 | wide | completed_missed |
| S005 | -18.391331679 | nominal | completed_missed |
| S005 | -18.391331679 | wide | completed_missed |
| S006 | -17.664770002 | nominal | completed_missed |
| S006 | -17.664770002 | wide | completed_missed |
| S007 | -17.383866474 | nominal | completed_missed |
| S007 | -17.383866474 | wide | completed_missed |
| S008 | -16.838013100 | nominal | completed_missed |
| S008 | -16.838013100 | wide | completed_missed |
| S009 | -16.626806539 | nominal | completed_missed |
| S009 | -16.626806539 | wide | completed_missed |
| S010 | -16.087304462 | nominal | completed_missed |
| S010 | -16.087304462 | wide | completed_missed |
| S011 | -15.981757338 | nominal | completed_missed |
| S011 | -15.981757338 | wide | completed_missed |
| S012 | -15.574805460 | nominal | completed_missed |
| S012 | -15.574805460 | wide | completed_missed |
| S013 | -15.026194229 | nominal | completed_missed |
| S013 | -15.026194229 | wide | completed_missed |
| S014 | -14.434040255 | nominal | completed_missed |
| S014 | -14.434040255 | wide | completed_delivered |
| S015 | -14.056655774 | nominal | completed_missed |
| S015 | -14.056655774 | wide | completed_delivered |
| S016 | -13.993115589 | nominal | completed_missed |
| S016 | -13.993115589 | wide | completed_delivered |
| S017 | -13.223650935 | nominal | completed_missed |
| S017 | -13.223650935 | wide | completed_delivered |
| S018 | -13.001834356 | nominal | completed_missed |
| S018 | -13.001834356 | wide | completed_delivered |
| S019 | -12.559354544 | nominal | completed_missed |
| S019 | -12.559354544 | wide | completed_delivered |
| S020 | -12.279851402 | nominal | completed_missed |
| S020 | -12.279851402 | wide | completed_delivered |
| S021 | -11.993151545 | nominal | completed_missed |
| S021 | -11.993151545 | wide | completed_delivered |
| S022 | -11.286209527 | nominal | completed_missed |
| S022 | -11.286209527 | wide | completed_delivered |
| S023 | -10.853533761 | nominal | completed_missed |
| S023 | -10.853533761 | wide | completed_delivered |
| S024 | -10.547052733 | nominal | completed_missed |
| S024 | -10.547052733 | wide | completed_delivered |
| S025 | -10.249523928 | nominal | completed_missed |
| S025 | -10.249523928 | wide | completed_delivered |
| S026 | -9.677252884 | nominal | completed_missed |
| S026 | -9.677252884 | wide | completed_delivered |
| S027 | -9.288626658 | nominal | completed_missed |
| S027 | -9.288626658 | wide | completed_delivered |
| S028 | -9.049677810 | nominal | completed_missed |
| S028 | -9.049677810 | wide | completed_delivered |
| S029 | -8.780123965 | nominal | completed_missed |
| S029 | -8.780123965 | wide | completed_delivered |
| S030 | -8.173614649 | nominal | completed_delivered |
| S030 | -8.173614649 | wide | completed_delivered |
| S031 | -7.791353779 | nominal | completed_delivered |
| S031 | -7.791353779 | wide | completed_delivered |
| S032 | -7.577542284 | nominal | completed_delivered |
| S032 | -7.577542284 | wide | completed_delivered |
| S033 | -7.083312097 | nominal | completed_delivered |
| S033 | -7.083312097 | wide | completed_delivered |
| S034 | -6.471384584 | nominal | completed_delivered |
| S034 | -6.471384584 | wide | completed_delivered |
| S035 | -6.369712554 | nominal | completed_delivered |
| S035 | -6.369712554 | wide | completed_delivered |
| S036 | -5.898674344 | nominal | completed_delivered |
| S036 | -5.898674344 | wide | completed_delivered |
| S037 | -5.284110360 | nominal | completed_delivered |
| S037 | -5.284110360 | wide | completed_delivered |
| S038 | -4.838116235 | nominal | completed_delivered |
| S038 | -4.838116235 | wide | completed_delivered |
| S039 | -4.427964178 | nominal | completed_delivered |
| S039 | -4.427964178 | wide | completed_delivered |
| S040 | -4.190853810 | nominal | completed_delivered |
| S040 | -4.190853810 | wide | completed_delivered |
| S041 | -3.747950429 | nominal | completed_delivered |
| S041 | -3.747950429 | wide | completed_delivered |
| S042 | -3.333302360 | nominal | completed_delivered |
| S042 | -3.333302360 | wide | completed_delivered |
| S043 | -2.840332148 | nominal | completed_delivered |
| S043 | -2.840332148 | wide | completed_delivered |
| S044 | -2.492656893 | nominal | completed_delivered |
| S044 | -2.492656893 | wide | completed_delivered |
| S045 | -2.364063324 | nominal | completed_delivered |
| S045 | -2.364063324 | wide | completed_delivered |
| S046 | -1.674383664 | nominal | completed_delivered |
| S046 | -1.674383664 | wide | completed_delivered |
| S047 | -1.220673302 | nominal | completed_delivered |
| S047 | -1.220673302 | wide | completed_delivered |
| S048 | -1.043738322 | nominal | completed_delivered |
| S048 | -1.043738322 | wide | completed_delivered |
| S049 | -0.664305348 | nominal | completed_delivered |
| S049 | -0.664305348 | wide | completed_delivered |
| S050 | -0.357009747 | nominal | completed_delivered |
| S050 | -0.357009747 | wide | completed_delivered |
| S051 | 0.323384365 | nominal | completed_delivered |
| S051 | 0.323384365 | wide | completed_delivered |
| S052 | 0.751156692 | nominal | completed_delivered |
| S052 | 0.751156692 | wide | completed_delivered |
| S053 | 0.810323303 | nominal | completed_delivered |
| S053 | 0.810323303 | wide | completed_delivered |
| S054 | 1.491974696 | nominal | completed_delivered |
| S054 | 1.491974696 | wide | completed_delivered |
| S055 | 1.737858446 | nominal | completed_delivered |
| S055 | 1.737858446 | wide | completed_delivered |
| S056 | 2.375603753 | nominal | completed_delivered |
| S056 | 2.375603753 | wide | completed_delivered |
| S057 | 2.580512131 | nominal | completed_delivered |
| S057 | 2.580512131 | wide | completed_delivered |
| S058 | 2.990262723 | nominal | completed_delivered |
| S058 | 2.990262723 | wide | completed_delivered |
| S059 | 3.327255753 | nominal | completed_delivered |
| S059 | 3.327255753 | wide | completed_delivered |
| S060 | 3.842228154 | nominal | completed_delivered |
| S060 | 3.842228154 | wide | completed_delivered |
| S061 | 4.269835997 | nominal | completed_delivered |
| S061 | 4.269835997 | wide | completed_delivered |
| S062 | 4.503022936 | nominal | completed_delivered |
| S062 | 4.503022936 | wide | completed_delivered |
| S063 | 4.882850146 | nominal | completed_delivered |
| S063 | 4.882850146 | wide | completed_delivered |
| S064 | 5.442409360 | nominal | completed_delivered |
| S064 | 5.442409360 | wide | completed_delivered |
| S065 | 5.731883615 | nominal | completed_delivered |
| S065 | 5.731883615 | wide | completed_delivered |
| S066 | 6.298061595 | nominal | completed_delivered |
| S066 | 6.298061595 | wide | completed_delivered |
| S067 | 6.650384791 | nominal | completed_delivered |
| S067 | 6.650384791 | wide | completed_delivered |
| S068 | 6.872955650 | nominal | completed_delivered |
| S068 | 6.872955650 | wide | completed_delivered |
| S069 | 7.360671722 | nominal | completed_delivered |
| S069 | 7.360671722 | wide | completed_delivered |
| S070 | 7.712583732 | nominal | completed_delivered |
| S070 | 7.712583732 | wide | completed_delivered |
| S071 | 8.144516021 | nominal | completed_delivered |
| S071 | 8.144516021 | wide | completed_delivered |
| S072 | 8.794128137 | nominal | completed_missed |
| S072 | 8.794128137 | wide | completed_delivered |
| S073 | 9.068440134 | nominal | completed_missed |
| S073 | 9.068440134 | wide | completed_delivered |
| S074 | 9.251399418 | nominal | completed_missed |
| S074 | 9.251399418 | wide | completed_delivered |
| S075 | 9.744279659 | nominal | completed_missed |
| S075 | 9.744279659 | wide | completed_delivered |
| S076 | 10.099009304 | nominal | completed_missed |
| S076 | 10.099009304 | wide | completed_delivered |
| S077 | 10.498582256 | nominal | completed_missed |
| S077 | 10.498582256 | wide | completed_delivered |
| S078 | 11.138773623 | nominal | completed_missed |
| S078 | 11.138773623 | wide | completed_delivered |
| S079 | 11.473250977 | nominal | completed_missed |
| S079 | 11.473250977 | wide | completed_delivered |
| S080 | 11.937146749 | nominal | completed_missed |
| S080 | 11.937146749 | wide | completed_delivered |
| S081 | 12.117258562 | nominal | completed_missed |
| S081 | 12.117258562 | wide | completed_delivered |
| S082 | 12.501770085 | nominal | completed_missed |
| S082 | 12.501770085 | wide | completed_delivered |
| S083 | 13.095377256 | nominal | completed_missed |
| S083 | 13.095377256 | wide | completed_delivered |
| S084 | 13.351921735 | nominal | completed_missed |
| S084 | 13.351921735 | wide | completed_delivered |
| S085 | 13.979713414 | nominal | completed_missed |
| S085 | 13.979713414 | wide | completed_delivered |
| S086 | 14.227214466 | nominal | completed_missed |
| S086 | 14.227214466 | wide | completed_delivered |
| S087 | 14.662754699 | nominal | completed_missed |
| S087 | 14.662754699 | wide | completed_missed |
| S088 | 15.064359393 | nominal | completed_missed |
| S088 | 15.064359393 | wide | completed_missed |
| S089 | 15.350361474 | nominal | completed_missed |
| S089 | 15.350361474 | wide | completed_missed |
| S090 | 15.937680221 | nominal | completed_missed |
| S090 | 15.937680221 | wide | completed_missed |
| S091 | 16.052866919 | nominal | completed_missed |
| S091 | 16.052866919 | wide | completed_missed |
| S092 | 16.572504783 | nominal | completed_missed |
| S092 | 16.572504783 | wide | completed_missed |
| S093 | 16.817497127 | nominal | completed_missed |
| S093 | 16.817497127 | wide | completed_missed |
| S094 | 17.547659339 | nominal | completed_missed |
| S094 | 17.547659339 | wide | completed_missed |
| S095 | 17.717516135 | nominal | completed_missed |
| S095 | 17.717516135 | wide | completed_missed |
| S096 | 18.078997777 | nominal | completed_missed |
| S096 | 18.078997777 | wide | completed_missed |
| S097 | 18.746903827 | nominal | completed_missed |
| S097 | 18.746903827 | wide | completed_missed |
| S098 | 19.129249522 | nominal | completed_missed |
| S098 | 19.129249522 | wide | completed_missed |
| S099 | 19.417120995 | nominal | completed_missed |
| S099 | 19.417120995 | wide | completed_missed |
| S100 | 19.611102706 | nominal | completed_missed |
| S100 | 19.611102706 | wide | completed_missed |

## Limitations

This deterministic simulation characterizes only the tested cases, not physical reliability or factory performance. A held block can satisfy the geometric test. Different openings can also change finger speed and contacts; a difference in rates does not isolate a physical cause.
