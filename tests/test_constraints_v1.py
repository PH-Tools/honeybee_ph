from pathlib import Path

CONSTRAINTS = Path(__file__).resolve().parent.parent / "constraints-v1.txt"

LAST_V1_SET = [
    "honeybee-ph==1.33.105",
    "PHX==1.61.37",
    "PH-units==1.5.43",
    "honeybee-core==1.64.93",
    "honeybee-energy==1.128.16",
]


def test_the_last_v1_set_is_not_bumped():
    lines = CONSTRAINTS.read_text(encoding="utf-8").splitlines()
    pins = [line for line in lines if line and not line.startswith("#")]
    assert pins == LAST_V1_SET, (
        "constraints-v1.txt is the published way back to version 1 (docs/migrating-to-2.md), and its pins only "
        "install together. Take this file out of the change. If a bot made it, check 'exclude-paths' in "
        ".github/dependabot.yml."
    )
