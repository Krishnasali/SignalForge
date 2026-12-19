"""Generate a synthetic, chronological benchmark with a healthy prefix."""
import csv
import math
import random
from pathlib import Path


def samples(n=1200, seed=71):
    randomizer = random.Random(seed)
    noise = randomizer.gauss
    for i in range(n):
        load = 0.8 * math.sin(i / 19) + 0.4 * math.cos(i / 7)
        temp = 65 + 2.5 * load + noise(0, 0.7)
        vib = 2.1 + 0.23 * load + noise(0, 0.09)
        rpm = 1500 + 60 * load + noise(0, 14)
        pressure = 5 + 0.18 * load + noise(0, 0.075)
        fault = 1
        if 645 <= i < 661 or 989 <= i < 1006:
            temp += (i - (645 if i < 700 else 989)) * 0.64 + 2
        elif 753 <= i < 766 or 1133 <= i < 1148:
            vib += noise(1.0, 0.23)
            rpm -= 95
        elif 863 <= i < 884:
            pressure -= 0.75
        else:
            fault = 0
        yield [i, *(round(x, 3) for x in (temp, vib, rpm, pressure)), fault]


if __name__ == "__main__":
    with (Path(__file__).parent / "web/sample.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["step", "temperature", "vibration", "rpm", "pressure", "label"])
        writer.writerows(samples())
