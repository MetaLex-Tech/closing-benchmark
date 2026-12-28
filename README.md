# MetaLeX securities closing benchmark

An investor deposits $100,000 at $10 per share. The company delivers 6,000 shares and returns $40,000. Did it honor the subscription?

Check the amount the company accepted. If it accepted $60,000, the investor received the full allocation. If it accepted $100,000, the investor is still 4,000 shares short. The transfers look identical in both cases.

MetaLeX designed, administered and scored two tests of this problem using fictional records. The first asks a reader to reconstruct a closing. The second asks a programmer to implement the rules for 100 transaction histories. You can check both offline.

## Reconstruct the closing

Give participants only [the problem](exercise/problem.json). Keep the [instructions](exercise/instructions.txt) and [answer key](exercise/answers.txt) for the person who scores the exercise. To run the reference calculation from the repository root, use Node.js with no dependencies.

```sh
node exercise/replay.mjs
```

Compare the output with [the expected results](exercise/results.json). Award one point per correct answer.

| Check | Expected result |
| --- | --- |
| Delivery fails after A funds the subscription | A still has $100,000 in escrow. Nobody received units, a refund or proceeds. |
| The company accepts $60,000 from A and rejects B | A gets 6,000 units and $40,000 back. B gets $20,000 back. The company receives $59,400 and the platform receives $600. |
| The same settlement log arrives twice | Count the chain, transaction and log index once. Both replays must produce identical balances. |
| The company requires $60,000 net | The officer must stop. The largest permitted allocation leaves a $600 shortfall after the fee. |

Read the [exercise](https://www.metalex.tech/research/tokenization/closing-benchmark) and the [nine written answers and scores](exercise/trials.json). MetaLeX awarded 35 of 36 points. One answer reported twice the correct unit count when comparing the two histories. See the [written study](https://www.metalex.tech/research/tokenization/ai-closing-test) for the scoring decision.

## Evaluate a program

Start with the [implementation prompt](Implementation/prompt.txt). Each program takes one history and returns the units, refunds, escrow balances, fees, net proceeds and refused events, or a conflict error. The programming test uses **integer cents**. The written exercise uses whole dollars.

1. Give the implementer the prompt. For a blind test, withhold the [cases and expected outputs](Implementation/cases.json) until the program is final. The cases are now public, so disclose any prior access.
2. Compare the program's output for each case with its expected JSON. Ignore object key order. Require exact types, values and refusal order. An exception or mismatch earns zero for that case. Record an infrastructure failure as missing.
3. Count one point per full history. The 27 additional checks compare state just before a prohibited operation. They help explain errors and carry no points.

For example, case 3 includes a duplicate settlement. Case 4 adds a minimum net amount. Check that the issuer receives 5,940,000 cents in case 3 and that the attempted settlement in case 4 leaves A’s deposit in escrow.

| Web assistant, December 2026 | Program 1 | Program 2 | Program 3 |
| --- | ---: | ---: | ---: |
| ChatGPT | 6 | 100 | 100 |
| Gemini | 0 | 100 | 100 |
| Claude | 100 | 100 | 100 |

One program read the settlement batch at the wrong level of nesting. Another included a Markdown fence inside the code. We scored the original responses. The [diagnostic copies](Implementation/sensitivity.py) show what changed after each repair. The [collection log](Implementation/collection.json) records the model labels, interruptions and order of collection.

### Verify the archive without running submissions

```sh
python3 -B verify.py
```

The verifier uses the Python standard library. It checks the frozen files and compares all 900 archived outcomes with the expected answers, the [score sheet](Implementation/scores.csv) and the published totals. It also checks the recorded written scores. It cannot judge the prose independently.

### Replay the nine programs

Inspect the [submitted code](Implementation/submissions) before use. Follow the [sandbox instructions](Implementation/README.md) in a disposable offline copy on Linux with Python 3.14 and Bubblewrap. The scorer rewrites the results in that copy. Keep the sandbox enabled. The [study plan](Implementation/plan.md) explains the controls and scoring criteria.

Seven of nine programs passed all 100 histories. These repeated trials measure one component under fixed rules. They cannot establish a model ranking, the safety of a deployed product or whether a team can build a full platform. MetaLeX conducted the study without independent review.

## Related research

Read [the coding study](https://www.metalex.tech/research/tokenization/ai-coding-test) and [The mechanics of tokenization](https://www.metalex.tech/research/tokenization).

- [What should a tokenization protocol do?](https://www.metalex.tech/research/tokenization/tokenization-protocol)
- [Beyond ERC-3643](https://www.metalex.tech/research/tokenization/beyond-erc-3643)
- [Who can vote after a stockholder moves tokenized shares?](https://www.metalex.tech/research/tokenization/tokenized-shares-voting)
- [What happens when an onchain securities closing fails?](https://www.metalex.tech/research/tokenization/failed-securities-closing)
- [Can a law firm build its own tokenization platform with AI?](https://www.metalex.tech/research/tokenization/build-tokenization-platform-with-ai)
