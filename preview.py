"""Build an explicitly synthetic example for preview and UI tests."""

from tracker import publish, Path
from datetime import datetime, timezone
import shutil


def build():
    items = []
    runs = []
    t = 1781000000
    for j in range(20):
        stamp = datetime.fromtimestamp(t + j * 43200, timezone.utc).isoformat()
        runs.insert(
            0,
            dict(
                started=stamp,
                finished=stamp,
                status="complete",
                id=j + 1,
                stats=dict(observed=96),
                pages=4,
                checkpoint=4,
                duplicates=0,
            ),
        )
    for i in range(96):
        a = [
            "DHA Phase 5, Lahore",
            "Johar Town, Lahore",
            "Bahria Town, Lahore",
            "Model Town, Lahore",
            "Askari 11, Lahore",
            "Gulberg, Lahore",
        ][i % 6]
        m = [5, 10, 20, 3][i // 6 % 4]
        h = []
        for j in range(20):
            p = round(
                m
                * [4800000, 2900000, 2500000, 4300000, 3400000, 5200000][i % 6]
                * (
                    1
                    + (i % 9) / 50
                    + ((i + j * 3) % 13) / 100
                    - j * 0.006
                    + (0.3 if i % 11 == 0 and j == 19 else 0)
                )
            )
            h.append([t + j * 43200, p, a, m * 272.25, 3 + i % 3, 2 + i % 4, j + 1, j])
        items.append(
            dict(
                h=h,
                area=a,
                beds=h[-1][4],
                baths=h[-1][5],
                id=i + 100,
                title=f"Example {m} marla house",
                price=p,
                sqft=m * 272.25,
                land=str(m) + " Marla",
                url="",
            )
        )
    publish(dict(items=items, runs=runs, marla=272.25, demo=True))
    Path("site/index.html").replace("site/example.html")
    publish(dict(items=[], runs=[], marla=272.25))


if __name__ == "__main__":
    build()
