import csv
import random
from datetime import datetime, timedelta

random.seed(42)

MACHINES = [f"M-{random.randint(100000, 999999)}" for _ in range(200)]
TECHNICIANS = ["Alice Chen", "Bob Mueller", "Carlos Rivera", "Diana Patel",
                "Erik Johansson", "Fatima Al-Hassan", "Georg Schmidt", "Hannah Kim",
                "Ivan Petrov", "Julia Santos"]
CATEGORIES = ["mechanical", "electrical", "hydraulic", "pneumatic", "software", "calibration"]
SEVERITIES = ["low", "medium", "high", "critical"]

PROBLEMS = [
    ("sealing ring broken", "Inspected unit and found sealing ring cracked and leaking", "Replaced sealing ring and tested for leaks", "sealing ring"),
    ("bearing failure", "Excessive vibration detected, bearing worn beyond tolerance", "Replaced main bearing assembly", "bearing assembly"),
    ("motor overheating", "Motor temperature exceeding safe limits during operation", "Cleaned ventilation, replaced thermal paste", "thermal paste, air filter"),
    ("sensor malfunction", "Temperature sensor giving erratic readings", "Recalibrated sensor, replaced wiring harness", "wiring harness, sensor unit"),
    ("hydraulic leak", "Hydraulic fluid pooling under machine, pressure dropping", "Replaced hydraulic hose and fittings", "hydraulic hose, O-rings"),
    ("software error", "Control panel showing error code E-4012, machine not starting", "Updated firmware to v3.2.1, reset controller", "controller board"),
    ("belt wear", "Drive belt showing signs of cracking and glazing", "Replaced drive belt and adjusted tension", "drive belt, tensioner pulley"),
    ("valve stuck", "Pneumatic valve not actuating, causing production stoppage", "Cleaned valve assembly, replaced solenoid", "solenoid, valve seals"),
    ("alignment issue", "Output quality degraded due to misalignment of cutting head", "Realigned cutting head using laser alignment tool", "alignment shims"),
    ("coolant system failure", "Coolant not circulating, machine overheating during cuts", "Flushed coolant system, replaced pump", "coolant pump, coolant fluid"),
    ("electrical short", "Intermittent power loss traced to damaged cable near hinge", "Replaced damaged cable run and added strain relief", "power cable, strain relief clamp"),
    ("pressure drop", "System pressure falling below operating threshold", "Found and patched micro-leak in pressure vessel", "pressure vessel gasket"),
]

def generate_reports(n=5000):
    rows = []
    start_date = datetime(2023, 1, 1)
    for i in range(1, n + 1):
        problem = random.choice(PROBLEMS)
        days_offset = random.randint(0, 800)
        report_date = (start_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
        machine = random.choice(MACHINES)
        tech = random.choice(TECHNICIANS)
        cat = random.choice(CATEGORIES)
        severity = random.choice(SEVERITIES)
        summary = f"{problem[0]} on {machine}"
        description = f"{problem[1]}. Machine {machine} was reported by operator during routine check."
        resolution = f"{problem[2]}. Verified fix and returned machine to service."
        parts = problem[3]
        rows.append((i, machine, report_date, tech, cat, summary, description, resolution, parts, severity))
    return rows

if __name__ == "__main__":
    rows = generate_reports(5000)
    with open("data/service_reports.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "machine_id", "report_date", "technician", "category",
                        "summary", "description", "resolution", "parts_replaced", "severity"])
        writer.writerows(rows)
    print(f"Generated {len(rows)} rows -> data/service_reports.csv")