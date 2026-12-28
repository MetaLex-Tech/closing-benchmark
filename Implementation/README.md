# MetaLeX implementation test

All inputs are fictional. No code in this package should handle a live financing.

All nine first answers are in. Each of the three Claude Sonnet 5.5 Medium programs passed 100 of 100 histories. Each also passed the 27 unscored checks of the state before a prohibited event. Seven of nine programs passed every history. These repeated trials cover one in-memory component under explicit rules. They cannot establish a model ranking or the safety of a live system.

Claude had no credits available during the initial collection. We obtained all three answers after the December 16 reset in separate incognito chats, after scoring the other six programs. We verified the initial archive and frozen files before resuming. The collection log records the settings and times. No trial is missing.

The submission files contain AI-generated source. Inspect them before use. The scorer expects Linux, Bubblewrap at /usr/bin/bwrap, Python 3.14 at /usr/bin/python3 and support for unprivileged namespaces. The tested interpreter was Python 3.14.10. Use a disposable offline environment. Do not disable the sandbox or use this runner for arbitrary unreviewed code.

Extract a fresh copy and open a terminal in the extracted Implementation directory. Check the archived artifacts before running any scripts. Replays write to the results directory. Run the following commands from the extracted directory.

    sha256sum -c manifest.sha256
    sha256sum -c freeze.sha256
    /usr/bin/python3 -B validate.py
    /usr/bin/python3 -B score.py chatgpt1.py chatgpt2.py chatgpt3.py
    /usr/bin/python3 -B score.py gemini1.py gemini2.py gemini3.py
    /usr/bin/python3 -B score.py claude1.py claude2.py claude3.py
    /usr/bin/python3 -B sensitivity.py
    sha256sum -c manifest.sha256

The score command takes filenames from submissions. No code or data needs to leave the machine.

Each results file holds an exact response or exception for each numbered history in cases.json. Prefix results are diagnostic. The reference uses decimal arithmetic. A second program uses integer arithmetic and separately implements the same rules. The controls belong to MetaLeX. They are excluded from the study totals. A diagnosis on a separate copy of ChatGPT 1 changes one line to isolate the input-shape issue. For Gemini 1 a separate diagnostic discards everything before the second function definition, including the embedded Markdown marker. Both diagnostic copies passed the full panel. Neither counts as a submission. The Gemini 1 label refers to the slot filled last after a service failure. See the collection log for ordering.

The original prompt is plain text with a final file newline. The browser sent the text without that newline. The local freeze digest covers the prompt, plan, fixtures, generator, oracle and scoring program. It documents local file integrity and does not constitute independent preregistration. To regenerate the cases use /usr/bin/python3 -B cases.py in a separate working copy and then check freeze.sha256.
