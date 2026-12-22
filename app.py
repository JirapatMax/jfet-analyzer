"""Standalone Flask web app for Lab 06: FET DC Bias & Q-Point Analyzer."""

from __future__ import annotations

from flask import Flask, render_template, request

from fet_bias import CASES as FET_CASES, parse_case_inputs as fet_parse_inputs, solve_case as fet_solve_case
from fet_charts import loadline_svg as fet_loadline_svg, transfer_svg as fet_transfer_svg
from fet_schematic import schematic_svg as fet_schematic_svg

app = Flask(__name__)

FET_DEFAULTS = {
    "EE01": {"vdd": "15", "rd": "2", "rs": "0", "idss": "8", "vp": "-4", "vg": "-2", "r1": "", "r2": "", "vt": "", "k": "", "rg": "1000"},
    "EE02": {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4", "vg": "", "r1": "", "r2": "", "vt": "", "k": "", "rg": "1000"},
    "EE03": {"vdd": "15", "rd": "1", "rs": "1", "idss": "8", "vp": "-4", "vg": "", "r1": "400", "r2": "100", "vt": "", "k": "", "rg": ""},
    "EE04": {"vdd": "15", "rd": "0.5", "rs": "0", "idss": "8", "vp": "-4", "vg": "1", "r1": "", "r2": "", "vt": "", "k": "", "rg": "1000"},
    "EE05": {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4", "vg": "", "r1": "", "r2": "", "vt": "", "k": "", "rg": "1000"},
    "EE06": {"vdd": "15", "rd": "0.5", "rs": "0.2", "idss": "8", "vp": "-4", "vg": "", "r1": "400", "r2": "100", "vt": "", "k": "", "rg": ""},
    "EE07": {"vdd": "15", "rd": "2", "rs": "0", "idss": "", "vp": "", "vg": "4", "r1": "", "r2": "", "vt": "2", "k": "1", "rg": "1000"},
    "EE08": {"vdd": "15", "rd": "2", "rs": "0.5", "idss": "", "vp": "", "vg": "", "r1": "200", "r2": "100", "vt": "2", "k": "0.5", "rg": ""},
    "EE09": {"vdd": "12", "rd": "2", "rs": "0", "idss": "", "vp": "", "vg": "", "r1": "", "r2": "", "vt": "2", "k": "1", "rg": "10000"},
}

FET_FIELDS = ("vdd", "rd", "rs", "r1", "r2", "rg", "vg", "idss", "vp", "vt", "k")


def _fet_defaults(case: str) -> dict[str, str]:
    base = {name: "" for name in FET_FIELDS}
    base.update(FET_DEFAULTS.get(case, FET_DEFAULTS["EE02"]))
    base["case"] = case
    return base


def _render_fet(raw, errors, result):
    case = (raw.get("case") or "EE02").upper()
    if case not in FET_CASES:
        case = "EE02"
    raw = {**_fet_defaults(case), **raw, "case": case}
    transfer = ""
    loadline = ""
    if result:
        schematic = fet_schematic_svg(case, result.get("inputs_echo", {}))
        transfer = fet_transfer_svg(result)
        loadline = fet_loadline_svg(result)
    else:
        try:
            vals, _ = fet_parse_inputs(case, raw)
        except Exception:
            vals = None
        schematic = fet_schematic_svg(case, vals or raw)
    return render_template(
        "fet.html",
        raw=raw,
        errors=errors,
        result=result,
        cases=FET_CASES,
        case=case,
        case_meta=FET_CASES[case],
        schematic=schematic,
        transfer_svg=transfer,
        loadline_svg=loadline,
    )


@app.get("/")
@app.get("/fet")
def fet_page():
    case = (request.args.get("case") or "EE02").upper()
    if case not in FET_CASES:
        case = "EE02"
    return _render_fet(_fet_defaults(case), {}, None)


@app.post("/")
@app.post("/fet")
def fet_calculate():
    case = (request.form.get("case") or "EE02").upper()
    raw = {name: request.form.get(name, "") for name in FET_FIELDS}
    raw["case"] = case
    if case not in FET_CASES:
        return _render_fet(raw, {"case": "unknown case"}, None), 400
    result, errors = fet_solve_case(case, raw)
    if errors:
        return _render_fet(raw, errors, None), 400
    return _render_fet(raw, {}, result)


if __name__ == "__main__":
    app.run(debug=True)
