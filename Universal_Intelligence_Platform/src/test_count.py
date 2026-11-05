from oilgas.problems_db import SECTIONS
for key, section in SECTIONS.items():
    print(f"{key}: {len(section['problems'])} problems")
print(f"\nTotal: {sum(len(s['problems']) for s in SECTIONS.values())}")
