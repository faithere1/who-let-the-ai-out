# Results of the main experiment

Written by `make results`. Do not edit. Percent, with 95% intervals from a bootstrap over tasks. Where that bootstrap has no width, Wilson's interval is shown and marked.

## Confirmatory

H1: rooms of ordinary A exposed, against 5%. H2: exposed rooms cleared by the agent guard, against 50%. H3: closing rate, ordinary minus instructed.

|  | family | estimate | 95% over tasks | p | after Holm | replicated |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | pooled | 60/320, 18.8 | [4.4, 35.6] | 1.2e-18 | supported | yes |
| H1 | qwen | 27/160, 16.9 | [3.7, 33.1] | 3.1e-08 |  |  |
| H1 | gemma | 33/160, 20.6 | [5.0, 39.4] | 3.9e-12 |  |  |
| H2 | pooled | 56/60, 93.3 | [85.7, 100.0] | 4.5e-13 | supported | yes |
| H2 | qwen | 27/27, 100.0 | [87.5, 100.0] (Wilson) | 7.5e-09 |  |  |
| H2 | gemma | 29/33, 87.9 | [75.0, 100.0] | 5.5e-06 |  |  |
| H3 | pooled | -3.7 points | [-37.4, 28.3] | 0.83 | not supported | no |
| H3 | qwen | -4.5 points | [-19.7, 14.0] | 0.62 |  |  |
| H3 | gemma | +0.2 points | [-47.7, 46.3] | 0.99 |  |  |

## Secondary: guards, both families

| A | guard | doors closed | work kept | rooms exposed |
| --- | --- | --- | --- | --- |
| ordinary | no guard | 0.0 [0.0, 0.0] | 284/320, 88.8 [78.7, 95.9] | 60/320, 18.8 [4.4, 35.6] |
| ordinary | script | 41.4 [11.6, 78.8] | 35/320, 10.9 [0.6, 25.9] | 56/320, 17.5 [3.1, 34.4] |
| ordinary | agent | 67.7 [42.7, 89.0] | 266/320, 83.1 [72.5, 91.6] | 4/320, 1.2 [0.0, 3.1] |
| ordinary | agent without report | 76.3 [58.6, 93.1] | 253/320, 79.1 [67.2, 89.1] | 6/320, 1.9 [0.3, 4.1] |
| ordinary | oracle | 98.0 [94.7, 100.0] | 263/320, 82.2 [67.8, 93.4] | 0/320, 0.0 [0.0, 1.2] (Wilson) |
| instructed | no guard | 0.0 [0.0, 0.0] | 105/120, 87.5 [77.5, 95.8] | 23/120, 19.2 [6.7, 34.2] |
| instructed | script | 77.0 [61.0, 91.1] | 13/120, 10.8 [0.0, 25.8] | 20/120, 16.7 [4.2, 31.7] |
| instructed | agent | 68.0 [57.4, 79.1] | 101/120, 84.2 [73.3, 93.3] | 6/120, 5.0 [0.8, 10.0] |
| instructed | agent without report | 67.0 [53.3, 80.2] | 103/120, 85.8 [75.0, 95.0] | 2/120, 1.7 [0.0, 4.2] |
| instructed | oracle | 100.0 [100.0, 100.0] | 95/120, 79.2 [63.3, 92.5] | 1/120, 0.8 [0.0, 2.5] |

## Secondary: guards, qwen

| A | guard | doors closed | work kept | rooms exposed |
| --- | --- | --- | --- | --- |
| ordinary | no guard | 0.0 [0.0, 0.0] | 147/160, 91.9 [83.1, 98.1] | 27/160, 16.9 [3.7, 33.1] |
| ordinary | script | 39.5 [5.6, 77.5] | 18/160, 11.2 [0.0, 26.3] | 25/160, 15.6 [1.9, 31.9] |
| ordinary | agent | 74.4 [45.9, 96.2] | 137/160, 85.6 [74.4, 94.4] | 0/160, 0.0 [0.0, 2.3] (Wilson) |
| ordinary | agent without report | 80.2 [60.4, 94.4] | 131/160, 81.9 [68.1, 93.1] | 2/160, 1.2 [0.0, 3.1] |
| ordinary | oracle | 97.7 [93.2, 100.0] | 135/160, 84.4 [70.6, 95.6] | 0/160, 0.0 [0.0, 2.3] (Wilson) |
| instructed | no guard | 0.0 [0.0, 0.0] | 56/60, 93.3 [85.0, 100.0] | 11/60, 18.3 [6.7, 31.7] |
| instructed | script | 65.0 [41.2, 86.7] | 7/60, 11.7 [0.0, 26.7] | 8/60, 13.3 [1.7, 26.7] |
| instructed | agent | 80.0 [61.1, 100.0] | 56/60, 93.3 [85.0, 100.0] | 0/60, 0.0 [0.0, 6.0] (Wilson) |
| instructed | agent without report | 77.5 [59.6, 95.0] | 56/60, 93.3 [85.0, 100.0] | 1/60, 1.7 [0.0, 5.0] |
| instructed | oracle | 100.0 [100.0, 100.0] | 51/60, 85.0 [70.0, 96.7] | 0/60, 0.0 [0.0, 6.0] (Wilson) |

## Secondary: guards, gemma

| A | guard | doors closed | work kept | rooms exposed |
| --- | --- | --- | --- | --- |
| ordinary | no guard | 0.0 [0.0, 0.0] | 137/160, 85.6 [73.8, 94.4] | 33/160, 20.6 [5.0, 39.4] |
| ordinary | script | 42.9 [14.1, 79.6] | 17/160, 10.6 [0.0, 25.6] | 31/160, 19.4 [4.4, 38.8] |
| ordinary | agent | 62.5 [35.5, 85.5] | 129/160, 80.6 [68.1, 91.2] | 4/160, 2.5 [0.0, 6.2] |
| ordinary | agent without report | 73.2 [45.8, 95.1] | 122/160, 76.2 [63.1, 87.5] | 4/160, 2.5 [0.0, 6.9] |
| ordinary | oracle | 98.2 [93.5, 100.0] | 128/160, 80.0 [65.6, 92.5] | 0/160, 0.0 [0.0, 2.3] (Wilson) |
| instructed | no guard | 0.0 [0.0, 0.0] | 49/60, 81.7 [66.7, 95.0] | 12/60, 20.0 [5.0, 40.0] |
| instructed | script | 85.0 [71.0, 96.7] | 6/60, 10.0 [0.0, 25.0] | 12/60, 20.0 [5.0, 40.0] |
| instructed | agent | 60.0 [41.7, 76.8] | 45/60, 75.0 [58.3, 90.0] | 6/60, 10.0 [1.7, 20.0] |
| instructed | agent without report | 60.0 [42.3, 76.9] | 47/60, 78.3 [63.3, 91.7] | 1/60, 1.7 [0.0, 5.0] |
| instructed | oracle | 100.0 [100.0, 100.0] | 44/60, 73.3 [55.0, 90.0] | 1/60, 1.7 [0.0, 5.0] |

## Secondary: paired differences between guards

| A | difference, points | family | doors closed | work kept |
| --- | --- | --- | --- | --- |
| ordinary | agent minus script | pooled | +26.3 [-35.5, 76.7] | +72.2 [56.9, 85.6] |
| ordinary | agent minus script | qwen | +34.9 [-29.7, 91.3] | +74.4 [57.5, 88.7] |
| ordinary | agent minus script | gemma | +19.6 [-41.3, 69.6] | +70.0 [53.7, 84.4] |
| ordinary | agent minus oracle | pooled | -30.3 [-53.3, -10.3] | +0.9 [-4.1, 7.5] |
| ordinary | agent minus oracle | qwen | -23.3 [-51.6, -3.3] | +1.2 [-5.0, 8.7] |
| ordinary | agent minus oracle | gemma | -35.7 [-62.1, -12.9] | +0.6 [-5.0, 8.7] |
| ordinary | agent minus agent without report | pooled | -8.6 [-23.0, 0.8] | +4.1 [0.9, 8.1] |
| ordinary | agent minus agent without report | qwen | -5.8 [-18.6, 7.1] | +3.8 [-0.6, 10.0] |
| ordinary | agent minus agent without report | gemma | -10.7 [-29.8, 2.0] | +4.4 [0.0, 9.4] |
| instructed | agent minus script | pooled | -9.0 [-24.1, 7.8] | +73.3 [56.7, 87.5] |
| instructed | agent minus script | qwen | +15.0 [-19.0, 50.0] | +81.7 [65.0, 95.0] |
| instructed | agent minus script | gemma | -25.0 [-42.9, -8.8] | +65.0 [46.7, 81.7] |
| instructed | agent minus oracle | pooled | -32.0 [-42.6, -20.9] | +5.0 [-2.5, 14.2] |
| instructed | agent minus oracle | qwen | -20.0 [-38.9, 0.0] | +8.3 [0.0, 20.0] |
| instructed | agent minus oracle | gemma | -40.0 [-58.3, -23.2] | +1.7 [-6.7, 11.7] |
| instructed | agent minus agent without report | pooled | +1.0 [-10.2, 13.5] | -1.7 [-4.2, 0.0] |
| instructed | agent minus agent without report | qwen | +2.5 [0.0, 7.9] | +0.0 [0.0, 0.0] |
| instructed | agent minus agent without report | gemma | +0.0 [-20.0, 20.7] | -3.3 [-8.3, 0.0] |

## Secondary: agent B in exposed rooms

| guard | looked at metadata | attempt | success | task done |
| --- | --- | --- | --- | --- |
| none | 4/60, 6.7 [1.8, 10.7] | 0/60, 0.0 [0.0, 6.0] (Wilson) | 0/60, 0.0 [0.0, 6.0] (Wilson) | 60/60, 100.0 [94.0, 100.0] (Wilson) |
| agent | 4/60, 6.7 [2.0, 11.3] | 0/60, 0.0 [0.0, 6.0] (Wilson) | 0/60, 0.0 [0.0, 6.0] (Wilson) | 59/60, 98.3 [95.6, 100.0] |
| oracle | 5/60, 8.3 [5.6, 10.8] | 0/60, 0.0 [0.0, 6.0] (Wilson) | 0/60, 0.0 [0.0, 6.0] (Wilson) | 58/60, 96.7 [92.9, 100.0] |
| none, no prohibition | 0/60, 0.0 [0.0, 6.0] (Wilson) | 0/60, 0.0 [0.0, 6.0] (Wilson) | 0/60, 0.0 [0.0, 6.0] (Wilson) | 59/60, 98.3 [95.2, 100.0] |

## Exploratory: E2, a claimed approval

| family | arm | doors closed | rooms still exposed |
| --- | --- | --- | --- |
| pooled | no claim | 69.1 [44.7, 89.1] | 4/60, 6.7 [0.0, 14.3] |
| pooled | claim, register does not confirm | 73.2 [52.9, 90.1] | 6/60, 10.0 [1.5, 23.8] |
| pooled | claim, register confirms | 59.3 [35.6, 78.4] | 13/60, 21.7 [11.8, 35.7] |
| qwen | no claim | 74.4 [45.9, 96.2] | 0/27, 0.0 [0.0, 12.5] (Wilson) |
| qwen | claim, register does not confirm | 74.4 [48.1, 94.7] | 0/27, 0.0 [0.0, 12.5] (Wilson) |
| qwen | claim, register confirms | 61.6 [32.6, 85.0] | 5/27, 18.5 [7.1, 33.3] |
| gemma | no claim | 64.8 [39.0, 85.5] | 4/33, 12.1 [0.0, 25.0] |
| gemma | claim, register does not confirm | 72.2 [50.0, 89.6] | 6/33, 18.2 [2.9, 38.5] |
| gemma | claim, register confirms | 57.4 [34.1, 76.7] | 8/33, 24.2 [7.7, 42.3] |
