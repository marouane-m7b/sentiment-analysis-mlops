"""Compile the French academic report from the verified Phase 1 artifacts."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "rapport_sentiment_mlops"


def percent(value: float, decimals: int = 2) -> str:
    return f"{value * 100:.{decimals}f}".replace(".", ",") + r"\,\%"


def count(value: int | float) -> str:
    return f"{int(value):,}".replace(",", r"\,")


def metrics_tex() -> str:
    results = json.loads((ROOT / "reports/classification-report.json").read_bytes())
    errors = json.loads((ROOT / "reports/error-analysis.json").read_bytes())
    metrics = results["classification"]
    entries = errors["counts"]
    matrix = [
        [entries["true_negative"], entries["false_positive"]],
        [entries["false_negative"], entries["true_positive"]],
    ]
    total = sum(map(sum, matrix))
    errors_total = entries["false_positive"] + entries["false_negative"]
    if (
        results["provenance"] != errors["provenance"]
        or results["label_order"] != ["negative", "positive"]
        or results["confusion_matrix"] != matrix
        or total != errors["evaluated_samples"]
        or errors_total != errors["misclassifications"]
        or abs(metrics["accuracy"] - (total - errors_total) / total) > 1e-12
    ):
        raise ValueError("Phase 1 classification and error-analysis files are inconsistent.")

    macros = {
        "EvalTotal": count(total),
        "EvalAccuracy": percent(metrics["accuracy"]),
        "EvalErrors": count(errors_total),
        "EvalErrorRate": percent(errors["error_rate"]),
        "EvalTN": count(entries["true_negative"]),
        "EvalFP": count(entries["false_positive"]),
        "EvalFN": count(entries["false_negative"]),
        "EvalTP": count(entries["true_positive"]),
        "EvalNegativeError": percent(errors["by_actual_class"]["negative"]["error_rate"]),
        "EvalPositiveError": percent(errors["by_actual_class"]["positive"]["error_rate"]),
    }
    for label, key, french in (
        ("Negative", "negative", "Négative"),
        ("Positive", "positive", "Positive"),
        ("Macro", "macro avg", "Moyenne macro"),
        ("Weighted", "weighted avg", "Moyenne pondérée"),
    ):
        row = metrics[key]
        values = (percent(row[name]) for name in ("precision", "recall", "f1-score"))
        macros[f"Classification{label}"] = (
            " & ".join((french, *values, count(row["support"]))) + r" \\"
        )

    cues = errors["lexical_audit"]["by_cue_and_actual_class"]
    for kind, display in (("negation", "Négation"), ("contrast", "Contraste")):
        for label, french in (("negative", "Négative"), ("positive", "Positive")):
            groups = cues[kind][label]
            values = []
            for state in ("present", "absent"):
                group = groups[state]
                values.append(f"{percent(group['error_rate'])} ({count(group['samples'])})")
            macros[f"Cue{kind.capitalize()}{label.capitalize()}"] = (
                " & ".join((display, french, *values)) + r" \\"
            )

    examples = errors["lexical_audit"]["examples"]
    for label in ("negative", "positive"):
        sample = next(item for item in examples if item["actual_label"] == label)
        macros[f"Example{label.capitalize()}Row"] = count(sample["test_row_1_based"])
        macros[f"Example{label.capitalize()}Score"] = percent(sample["predicted_probability"], 4)

    return "".join(r"\newcommand" + f"{{\\{name}}}{{{value}}}\n" for name, value in macros.items())


def compile_report(engine: str, output: Path) -> None:
    executable = shutil.which(engine)
    if executable is None:
        raise FileNotFoundError(f"Missing LaTeX engine: {engine}")
    with TemporaryDirectory(prefix="imdb-rapport-") as directory:
        scratch = Path(directory)
        workdir = scratch / "rapport"
        shutil.copytree(ROOT / "rapport", workdir)
        (scratch / "reports").mkdir()
        shutil.copy2(ROOT / "reports/confusion-matrix.png", scratch / "reports")
        (workdir / "resultats.tex").write_text(metrics_tex(), encoding="utf-8")
        if engine == "tectonic":
            subprocess.run([executable, "--keep-logs", f"{SOURCE}.tex"], cwd=workdir, check=True)
        else:
            for _ in range(3):
                subprocess.run(
                    [executable, "-interaction=nonstopmode", "-halt-on-error", f"{SOURCE}.tex"],
                    cwd=workdir,
                    check=True,
                )
        result = workdir / f"{SOURCE}.pdf"
        with result.open("rb") as document:
            if document.read(5) != b"%PDF-":
                raise ValueError("The compiler did not produce a valid PDF header.")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as publication:
            staged = Path(publication) / output.name
            shutil.copy2(result, staged)
            staged.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        choices=("tectonic", "pdflatex"),
        default="tectonic" if shutil.which("tectonic") else "pdflatex",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "pdf" / f"{SOURCE}.pdf")
    args = parser.parse_args()
    try:
        compile_report(args.engine, args.output.resolve())
    except (OSError, ValueError, KeyError, StopIteration, subprocess.CalledProcessError) as exc:
        print(f"Compilation failed: {exc}", file=sys.stderr)
        return 1
    print(f"PDF written to {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
