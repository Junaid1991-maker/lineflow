# LineFlow

A small line-balancing tool for a sewing line. Enter the operations, cycle times and operators, and it shows the bottleneck, line efficiency, daily output, takt time, and which operator move would balance the line better.

> **Demo uses simulated data.** Cycle times are assumed, not a time study. No real factory is shown.

![LineFlow page](docs/screenshot.png)

## The maths
| Result | Formula |
|---|---|
| Effective cycle time | cycle time ÷ operators |
| Bottleneck | the operation with the highest effective cycle time |
| Daily output | shift seconds ÷ bottleneck time, rounded down |
| Takt time | shift seconds ÷ target output |
| Line efficiency % | total cycle time ÷ (total operators × bottleneck time) × 100 |
| Balance delay % | 100 − line efficiency |
| Minimum operators | total cycle time ÷ takt time, rounded up |

**Rebalance rule:** move 1 operator to the bottleneck from the operation that stays fastest without them. That operation must have 2 or more operators and stay below the current bottleneck time. If nobody can be spared, the tool shows what adding an operator would do. The new efficiency is always calculated.

## The sample line, checked by hand
18 operations, 34 operators, 480-minute shift, target 800 pieces.

Total cycle time: 18 + 60 + 33 + 50 + 26 + 26 + 50 + 90 + 50 + 69 + 40 + 27 + 42 + 63 + 33 + 36 + 100 + 30 = **843 s**

| | Before | After moving 1 operator from Join inseam to Join side seams |
|---|---|---|
| Join side seams | 40 ÷ 1 = 40 s | 40 ÷ 2 = 20 s |
| Join inseam | 42 ÷ 3 = 14 s | 42 ÷ 2 = 21 s |
| Bottleneck | Join side seams, 40 s | Attach back pockets, 69 ÷ 2 = 34.5 s |
| Line efficiency | 843 ÷ (34 × 40) = **62.0%** | 843 ÷ (34 × 34.5) = **71.9%** |
| Balance delay | 38.0% | 28.1% |
| Daily output | 28,800 ÷ 40 = **720** | 28,800 ÷ 34.5 = **834** |

Takt time is 28,800 ÷ 800 = 36 s, so the line misses the target before the move and meets it after. Minimum operators: 843 ÷ 36 = 23.4, so 24.

**About the 62% to 72%:** the sample's times and operator counts were chosen to give this result, echoing the line-balancing step in [DenimFlow](https://github.com/Junaid1991-maker/denimflow), a simulated project. DenimFlow gets there by grouping operations into stations; LineFlow moves operators between fixed operations. It is not a measured factory result.

## Limits
One line and one style at a time. Machine types, operator skill, absence, breakdowns and rework are not modelled, and each operator works on one operation only. An engineer should check every move.

## Files
| File | What it does |
|---|---|
| `balancing.py` | All the calculations and the sample line |
| `app.py` | The Streamlit page |
| `tests/test_balancing.py` | 14 automated tests |
| `requirements.txt` | Packages needed |

## Put it online (free, in the browser)
1. On GitHub, create a public repository named `lineflow`. Choose **uploading an existing file** and drag in everything from this folder.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub and click **Create app**.
3. Pick the repository and set the main file to `app.py`. Under **App URL** you can choose a name. Deploy.

On the free plan, an app with no visitors for 12 hours goes to sleep. A visitor wakes it with one click.

## Run it on a computer
Needs Python 3.11 or newer.

    pip install -r requirements.txt
    streamlit run app.py

To run the tests: `pip install pytest`, then `pytest`.

## Author
M. Junaid Iqbal · [iamjunaidiqbal.com](https://iamjunaidiqbal.com)
