"""Stop a development worker after a real response, before persistence, then resume twice."""

import subprocess
import sys
from .common import STATE, HIST, RESULTS, report, sha, require, compact
from .physics import generate, observe
from .ledger import exchange, identify, interrupt


def main():
    folder = STATE / "break-test"
    obs = observe(generate(195721, 2))
    body = dict(
        model=HIST["model"],
        messages=[
            dict(
                role="user",
                content="Is one isolated valley visible in these through powers? Reply yes or no. "
                + compact(obs),
            )
        ],
        stream=False,
        think=False,
        options={**HIST["options"], "num_predict": 12},
    )
    if "--child" in sys.argv:

        def stop():
            # Verify that the worker reached the post-send hook.
            (folder / "crossed").touch()
            interrupt()

        exchange(folder, body, hook=stop)
        return
    if not folder.exists():
        identify()
        process = subprocess.run([sys.executable, "-m", __spec__.name, "--child"])
        require(process.returncode == 86, "interruption not exercised")
    require((folder / "crossed").exists(), "missing interruption marker")
    one = exchange(folder, body)
    saved = sha(folder / "first.json")
    two = exchange(folder, body)
    require(
        one == two
        and saved == sha(folder / "first.json")
        and one["error"] == "uncertain_send_after_interruption",
        "unexpected resend",
    )
    report(
        RESULTS / "resume.json",
        dict(
            first_worker_exit=86,
            status=two["error"],
            intent=sha(folder / "intent.json"),
            receipt=saved,
            resumed_twice=True,
            reissues=0,
            scope="development only",
        ),
    )
    print("after-send interruption, recovered as pending failure; no retransmission")


if __name__ == "__main__":
    main()
