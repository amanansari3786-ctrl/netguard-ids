
import shutil
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCS=ROOT/"docs"
BUILD=DOCS/"_build"; BUILD.mkdir(exist_ok=True)
# move all helper .py scripts into docs/_build (keep final deliverables + notes at docs root)
for p in sorted(DOCS.glob("_*.py")):
    shutil.move(str(p), str(BUILD/p.name))
    print("MOVED", p.name, "->", BUILD/p.name)
# keep render evidence but move into _build too? keep _render for verification trail.
# Final check of deliverables
for f in ["OUTLINE.md","Project_Report.docx","Project_Presentation.pptx","BASELINE_COMPARE_AFTER_DOCS.md",
          "BASELINE_COMPARE_AFTER_DOCS.txt","figures/architecture.png","figures/er_diagram.png","figures/integrity_flow.png"]:
    p=DOCS/f
    print("PRESENT" if p.exists() else "MISSING", f, p.stat().st_size if p.exists() else 0)
